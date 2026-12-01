"""做地图：OpenStreetMap 的路 + 地点 → data/map.json（网站不需要它，改了 places.csv 才运行）"""
import csv
import json
import math
import os

FOLDER = os.path.dirname(os.path.abspath(__file__))

CAR = {"service", "residential", "tertiary", "tertiary_link", "unclassified"}
FOOT = CAR | {"footway", "path", "steps", "pedestrian", "track"}
LAT0, LON0 = 2.8325, 101.7040


def xy(lat, lon):
    """latitude and longitude -> metres"""
    return (round((lon - LON0) * 111320 * math.cos(math.radians(LAT0)), 2),
            round((lat - LAT0) * 110540, 2))


def reach(links, start):
    """All points we can get to from start."""
    seen, stack = set(), [start]
    while stack:
        u = stack.pop()
        if u not in seen:
            seen.add(u)
            stack += links.get(u, [])
    return seen


def main_part(roads, key, oneway):
    """The biggest set of points that can all reach each other."""
    out, back = {}, {}
    for (u, v), r in roads.items():
        if r[key]:
            for a, b in [(u, v)] if oneway and r["oneway"] else [(u, v), (v, u)]:
                out.setdefault(a, []).append(b)
                back.setdefault(b, []).append(a)
    left, best = set(out), set()
    while left:
        start = next(iter(sorted(left)))
        part = reach(out, start) & reach(back, start)
        best = max(best, part, key=len)
        left -= part
    return best


def main():
    with open(FOLDER + "/osm_raw.json", encoding="utf-8") as f:
        items = json.load(f)["elements"]
    with open(FOLDER + "/places.csv", encoding="utf-8-sig", newline="") as f:
        places = list(csv.DictReader(f))

    # 1. every small piece of road
    roads = {}
    for w in items:
        kind = w.get("tags", {}).get("highway")
        if w["type"] == "way" and kind in FOOT:
            points = [xy(p["lat"], p["lon"]) for p in w["geometry"]]
            for p, q in zip(points, points[1:]):
                if p != q and (p, q) not in roads and (q, p) not in roads:
                    roads[p, q] = {"can_walk": True, "can_drive": kind in CAR, "way": w["id"],
                                   "oneway": w["tags"].get("oneway") == "yes",
                                   "kind": kind, "shape": [p, q]}
    walk_part = main_part(roads, "can_walk", False)
    car_part = main_part(roads, "can_drive", True)

    # 2. connect every place to the nearest road
    ids, where = {}, {}
    for k, p in enumerate(places, 1):
        pid, at = f"P{k:02}", xy(float(p["lat"]), float(p["lon"]))
        while at in where or any(at in r for r in roads):       # keep points different
            at = (at[0] + 0.5, at[1])
        ids[pid], where[at] = p["name"], pid
        foot = min(walk_part, key=lambda q: math.dist(at, q))
        car = min(car_part, key=lambda q: math.dist(at, q))
        for q, walk, drive in ([(foot, True, True)] if foot == car else
                               [(foot, True, False), (car, False, True)]):
            if not walk and math.dist(at, q) > 80:              # no car road nearby
                print(p["name"], "cannot be reached by car")
                continue
            roads[at, q] = {"can_walk": walk, "can_drive": drive, "way": 0, "oneway": False,
                            "kind": "door", "shape": [at, q]}

    # 3. remove points that are only bends in a road (keep the shape)
    near = {}
    for (u, v), r in roads.items():
        near.setdefault(u, {})[v] = near.setdefault(v, {})[u] = r
    same = ("can_walk", "can_drive", "way", "oneway")
    for n in list(near):
        if n in where or len(near[n]) != 2:
            continue
        (a, r1), (b, r2) = near[n].items()
        if any(r1[k] != r2[k] for k in same) or b in near[a] or r1["kind"] == "door":
            continue
        if r1["shape"][-1] != n:                                # want a -> n -> b
            if r1["oneway"]:
                a, b, r1, r2 = b, a, r2, r1
            else:
                r1 = {**r1, "shape": r1["shape"][::-1]}
        if r2["shape"][0] != n:
            r2 = {**r2, "shape": r2["shape"][::-1]}
        if r1["shape"][-1] != n:
            r1 = {**r1, "shape": r1["shape"][::-1]}
        del near[a][n], near[b][n], near[n]
        near[a][b] = near[b][a] = {**r1, "shape": r1["shape"] + r2["shape"][1:]}

    # 4. save only the part that is connected to our places
    used = reach({n: list(near[n]) for n in near}, next(iter(where)))
    number = dict(where)
    for n in sorted(used - set(where)):
        number[n] = f"J{len(number) - len(where) + 1:03}"
    nodes = [{"id": i, "name": ids.get(i, i), "x": n[0], "y": n[1], "place": i in ids}
             for n, i in sorted(number.items(), key=lambda t: (t[1][0] != "P", t[1]))]
    edges, done = [], set()
    for n in used:
        for r in near[n].values():
            if id(r) in done:
                continue
            done.add(id(r))
            shape = r["shape"]
            u, v = number[shape[0]], number[shape[-1]]
            length = sum(math.dist(p, q) for p, q in zip(shape, shape[1:]))
            edges.append({"u": u, "v": v, "distance_m": math.ceil(length * 10) / 10,
                          "can_walk": r["can_walk"], "can_drive": r["can_drive"],
                          "oneway": r["oneway"], "kind": r["kind"], "shape": shape})
    edges.sort(key=lambda e: (e["u"], e["v"]))
    for k, e in enumerate(edges, 1):
        e["no"] = k
    buildings = [[xy(p["lat"], p["lon"]) for p in i["geometry"]] for i in items
                 if i["type"] == "way" and "building" in i.get("tags", {})]
    with open(FOLDER + "/../data/map.json", "w", encoding="utf-8") as f:
        json.dump({"nodes": nodes, "edges": edges, "buildings": buildings}, f)
    print(len(ids), "places,", len(nodes) - len(ids), "junctions,", len(edges), "roads")


if __name__ == "__main__":
    main()
