"""One-off: build the compact map data used by the `map` visual (engine/geo/*.json).

Sources (both free to use, credited in channel descriptions via SOURCES below):
- Countries: Natural Earth 1:10m admin-0 countries, India point of view (public domain)
  https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_10m_admin_0_countries_ind.geojson
- Indian states/UTs: DataMeet India "States/Admin2" (CC BY 4.0) https://github.com/datameet/maps
usage: python3 engine/geo/build_geo.py <ne_10m_admin_0_countries_ind.geojson> <Admin2.shp>
"""
import json, math, os, sys
import shapefile
from shapely.geometry import shape, mapping
from shapely.ops import transform

HERE = os.path.dirname(os.path.abspath(__file__))
R = 6371.0088

def laea(lon0, lat0):
    l0, p0 = math.radians(lon0), math.radians(lat0)
    def f(x, y, z=None):
        import numpy as np
        l, p = np.radians(x), np.radians(y)
        k = np.sqrt(2 / (1 + math.sin(p0) * np.sin(p) + math.cos(p0) * np.cos(p) * np.cos(l - l0)))
        return R * k * np.cos(p) * np.sin(l - l0), R * k * (math.cos(p0) * np.sin(p) - math.sin(p0) * np.cos(p) * np.cos(l - l0))
    return f

def km2(g):
    c = g.representative_point(); return transform(laea(c.x, c.y), g).area

def pack(g, tol):
    s = g.simplify(tol, preserve_topology=True)
    polys = [s] if s.geom_type == 'Polygon' else list(s.geoms)
    out = []
    for p in polys:
        ring = [[round(x, 3), round(y, 3)] for x, y in p.exterior.coords]
        if len(ring) >= 4: out.append(ring)
    return out

def main(ne, st):
    feats = json.load(open(ne, encoding='utf-8'))['features']; world = {}
    for f in feats:
        P = f['properties']; code = P['ADM0_A3']; g = shape(f['geometry'])
        if not g.is_valid: g = g.buffer(0)
        a = km2(g); c = g.representative_point()
        tol = 0.02 if a < 2e4 else (0.04 if a < 3e5 else 0.08)
        world[code] = {'name': P['NAME'], 'area': round(a), 'c': [round(c.x, 2), round(c.y, 2)], 'cont': P['CONTINENT'], 'p': pack(g, tol)}
    json.dump(world, open(os.path.join(HERE, 'world.json'), 'w'), separators=(',', ':'))
    r = shapefile.Reader(st); states = {}
    for rec, shp in zip(r.records(), r.shapes()):
        g = shape(shp.__geo_interface__)
        if not g.is_valid: g = g.buffer(0)
        a = km2(g); c = g.representative_point()
        states[rec['ST_NM']] = {'area': round(a), 'c': [round(c.x, 2), round(c.y, 2)], 'p': pack(g, 0.02 if a > 5e3 else 0.005)}
    json.dump(states, open(os.path.join(HERE, 'india_states.json'), 'w'), separators=(',', ':'))
    print(len(world), 'countries,', len(states), 'states; India', world['IND']['area'], 'km2')

if __name__ == '__main__': main(*sys.argv[1:3])
