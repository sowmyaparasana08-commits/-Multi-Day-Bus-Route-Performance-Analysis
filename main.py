def analyze_bus_routes(routes_config, daily_logs, target_speed_kmph=35.0):
    """
    Analyzes multi-day bus route performance across passenger demand,
    journey times, fuel usage, and bus capacities.

    routes_config format:
    {
        "RT-101": {
            "name": "City Center - Tech Park",
            "distance_km": 24.0,
            "bus_capacity": 50,
            "scheduled_mins": 45.0
        }
    }

    daily_logs format: list of dicts
    {
        "route_id": "RT-101",
        "day": "Day 1",
        "trips": 6,
        "total_passengers": 330,
        "total_journey_mins": 290.0,
        "fuel_liters": 42.0
    }
    """
    route_stats = {}

    for r_id, cfg in routes_config.items():
        route_stats[r_id] = {
            "route_id": r_id,
            "name": cfg["name"],
            "distance_km": float(cfg["distance_km"]),
            "bus_capacity": int(cfg["bus_capacity"]),
            "scheduled_mins": float(cfg["scheduled_mins"]),
            "days_recorded": 0,
            "total_trips": 0,
            "total_passengers": 0,
            "total_capacity_offered": 0,
            "total_distance_km": 0.0,
            "total_journey_mins": 0.0,
            "total_fuel_liters": 0.0,
            "overloaded_days": [],
            "peak_load_ratio": 0.0,
        }

    for entry in daily_logs:
        r_id = entry.get("route_id")
        if r_id not in route_stats:
            continue

        st = route_stats[r_id]
        day = entry.get("day", f"Day {st['days_recorded'] + 1}")
        trips = int(entry.get("trips", 0))
        passengers = int(entry.get("total_passengers", 0))
        journey_mins = float(entry.get("total_journey_mins", 0.0))
        fuel_liters = float(entry.get("fuel_liters", 0.0))

        capacity_offered = trips * st["bus_capacity"]
        day_distance = trips * st["distance_km"]
        load_ratio = (passengers / capacity_offered * 100.0) if capacity_offered > 0 else 0.0
        avg_pax_per_trip = (passengers / trips) if trips > 0 else 0.0

        st["days_recorded"] += 1
        st["total_trips"] += trips
        st["total_passengers"] += passengers
        st["total_capacity_offered"] += capacity_offered
        st["total_distance_km"] += day_distance
        st["total_journey_mins"] += journey_mins
        st["total_fuel_liters"] += fuel_liters

        if load_ratio > st["peak_load_ratio"]:
            st["peak_load_ratio"] = load_ratio

        if passengers > capacity_offered:
            overload_pax = passengers - capacity_offered
            st["overloaded_days"].append(
                f"{day}: {passengers}/{capacity_offered} pax ({load_ratio:.1f}% load, +{overload_pax} excess)"
            )
        elif avg_pax_per_trip > st["bus_capacity"]:
            st["overloaded_days"].append(
                f"{day}: Avg {avg_pax_per_trip:.1f} pax/trip exceeds bus capacity {st['bus_capacity']}"
            )

    # Compute overall metrics and composite operating efficiency score
    summary_rows = []
    for r_id, st in route_stats.items():
        avg_load_pct = (
            (st["total_passengers"] / st["total_capacity_offered"]) * 100.0
            if st["total_capacity_offered"] > 0
            else 0.0
        )
        avg_journey_mins = (
            (st["total_journey_mins"] / st["total_trips"])
            if st["total_trips"] > 0
            else 0.0
        )
        km_per_liter = (
            (st["total_distance_km"] / st["total_fuel_liters"])
            if st["total_fuel_liters"] > 0
            else 0.0
        )
        pax_per_liter = (
            (st["total_passengers"] / st["total_fuel_liters"])
            if st["total_fuel_liters"] > 0
            else 0.0
        )

        # Schedule adherence factor (1.0 when actual avg trip time <= scheduled time)
        if avg_journey_mins > 0 and st["scheduled_mins"] > 0:
            time_efficiency = min(1.2, st["scheduled_mins"] / avg_journey_mins)
        else:
            time_efficiency = 0.0

        # Penalty if route experiences overloaded days
        overload_penalty = 0.85 if len(st["overloaded_days"]) > 0 else 1.0

        # Composite operating efficiency index (higher is better)
        efficiency_score = round(
            (min(avg_load_pct, 100.0) * 0.40)
            + (min(km_per_liter * 10.0, 100.0) * 0.30)
            + (time_efficiency * 100.0 * 0.30)
            * overload_penalty,
            2,
        )

        summary_rows.append({
            "route_id": r_id,
            "name": st["name"],
            "days": st["days_recorded"],
            "trips": st["total_trips"],
            "passengers": st["total_passengers"],
            "capacity": st["total_capacity_offered"],
            "avg_load_pct": round(avg_load_pct, 2),
            "peak_load_pct": round(st["peak_load_ratio"], 2),
            "avg_journey_mins": round(avg_journey_mins, 2),
            "scheduled_mins": st["scheduled_mins"],
            "km_per_liter": round(km_per_liter, 2),
            "pax_per_liter": round(pax_per_liter, 2),
            "overloaded_days": st["overloaded_days"],
            "is_overloaded": len(st["overloaded_days"]) > 0,
            "efficiency_score": efficiency_score,
        })

    # Rank routes by efficiency score descending
    summary_rows.sort(key=lambda item: item["efficiency_score"], reverse=True)

    print("=" * 96)
    print("MULTI-DAY BUS ROUTE PERFORMANCE ANALYSIS")
    print("=" * 96)
    print(
        f"{'Rank':<4} | {'Route':<18} | {'Load %':>7} | {'Avg Time':>9} | "
        f"{'KM/L':>6} | {'Pax/L':>6} | {'Eff. Score':>10} | {'Status'}"
    )
    print("-" * 96)

    for rank, row in enumerate(summary_rows, start=1):
        route_label = f"{row['route_id']}"
        status = "OVERLOADED" if row["is_overloaded"] else "NORMAL"
        print(
            f"#{rank:<3} | {route_label:<18} | {row['avg_load_pct']:>6.1f}% | "
            f"{row['avg_journey_mins']:>6.1f}m | {row['km_per_liter']:>6.2f} | "
            f"{row['pax_per_liter']:>6.2f} | {row['efficiency_score']:>10.2f} | {status}"
        )

    print("\n--- DETAILED ROUTE DIAGNOSTICS ---")
    for row in summary_rows:
        print(f"\nRoute {row['route_id']} ({row['name']}):")
        print(
            f"  Total Demand: {row['passengers']} passengers across {row['trips']} trips "
            f"(Offered Seats: {row['capacity']}, Avg Load: {row['avg_load_pct']:.2f}%, Peak Load: {row['peak_load_pct']:.2f}%)"
        )
        print(
            f"  Journey Time: Avg {row['avg_journey_mins']:.2f} mins/trip "
            f"(Scheduled: {row['scheduled_mins']:.2f} mins/trip)"
        )
        print(
            f"  Fuel Usage  : {row['km_per_liter']:.2f} km/L | {row['pax_per_liter']:.2f} passengers/L "
            f"| Efficiency Score: {row['efficiency_score']:.2f}"
        )
        if row["overloaded_days"]:
            print("  Overload Alerts:")
            for alert in row["overloaded_days"]:
                print(f"    [OVERLOAD] {alert}")
        else:
            print("  Overload Alerts: None")

    print("=" * 96)
    return summary_rows


if __name__ == "__main__":
    routes = {
        "RT-101": {
            "name": "Central Station - IT Hub",
            "distance_km": 18.0,
            "bus_capacity": 48,
            "scheduled_mins": 40.0,
        },
        "RT-204": {
            "name": "North Suburb - University",
            "distance_km": 22.0,
            "bus_capacity": 52,
            "scheduled_mins": 50.0,
        },
        "RT-309": {
            "name": "Market Square - Harbor",
            "distance_km": 15.0,
            "bus_capacity": 40,
            "scheduled_mins": 35.0,
        },
    }

    logs = [
        # RT-101 across 3 days (Day 2 exceeds total capacity)
        {"route_id": "RT-101", "day": "Day 1", "trips": 6, "total_passengers": 250, "total_journey_mins": 246.0, "fuel_liters": 27.0},
        {"route_id": "RT-101", "day": "Day 2", "trips": 6, "total_passengers": 310, "total_journey_mins": 270.0, "fuel_liters": 29.0},
        {"route_id": "RT-101", "day": "Day 3", "trips": 6, "total_passengers": 240, "total_journey_mins": 240.0, "fuel_liters": 26.5},

        # RT-204 across 3 days (well within capacity, steady fuel efficiency)
        {"route_id": "RT-204", "day": "Day 1", "trips": 5, "total_passengers": 210, "total_journey_mins": 245.0, "fuel_liters": 28.0},
        {"route_id": "RT-204", "day": "Day 2", "trips": 5, "total_passengers": 225, "total_journey_mins": 250.0, "fuel_liters": 28.5},
        {"route_id": "RT-204", "day": "Day 3", "trips": 5, "total_passengers": 200, "total_journey_mins": 240.0, "fuel_liters": 27.5},

        # RT-309 across 3 days (overloaded on Day 1 and Day 3, slower journey times)
        {"route_id": "RT-309", "day": "Day 1", "trips": 6, "total_passengers": 265, "total_journey_mins": 255.0, "fuel_liters": 25.0},
        {"route_id": "RT-309", "day": "Day 2", "trips": 6, "total_passengers": 215, "total_journey_mins": 220.0, "fuel_liters": 23.0},
        {"route_id": "RT-309", "day": "Day 3", "trips": 6, "total_passengers": 255, "total_journey_mins": 260.0, "fuel_liters": 25.5},
    ]

    analyze_bus_routes(routes, logs)
