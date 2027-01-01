# -*- coding: utf-8 -*-
"""Telecharge le Copernicus DEM GLO-30 (Planetary Computer) et OpenStreetMap (Overpass). Un fichier present n'est pas repris."""
import os, json, time, hashlib, urllib.request, urllib.parse, datetime
import rasterio
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); UA = {'User-Agent': 'AMU-M1-GMS-Ankadivory/1.0 (university project)'}
DD, OD = (os.path.join(P, '03_Original_Data', n) for n in ('DEM', 'OpenStreetMap')); [os.makedirs(d, exist_ok=True) for d in (DD, OD)]
W, S, E, N = 46.88, -19.36, 47.97, -18.33          # emprise Landsat + environ 10 km
def get(url, data=None, t=300): return urllib.request.urlopen(urllib.request.Request(url, data=data, headers=UA), timeout=t).read()
meta = {'bbox_wgs84': [W, S, E, N], 'dem': [], 'osm': []}
q = json.loads(get(f'https://planetarycomputer.microsoft.com/api/stac/v1/search?collections=cop-dem-glo-30&bbox={W},{S},{E},{N}&limit=20'))
tok = {}
for it in q['features']:
    u = it['assets']['data']['href']; host, cont = u.split('/')[2].split('.')[0], u.split('/')[3]
    if (host, cont) not in tok: tok[host, cont] = json.loads(get(f'https://planetarycomputer.microsoft.com/api/sas/v1/token/{host}/{cont}'))['token']
    f = os.path.join(DD, os.path.basename(u))
    if not os.path.exists(f): b = get(u + '?' + tok[host, cont]); open(f + '.part', 'wb').write(b); os.replace(f + '.part', f)
    with rasterio.open(f) as s: s.checksum(1); print('DEM', os.path.basename(f), s.crs, s.shape, s.res, round(os.path.getsize(f)/1e6, 1), 'Mo', flush=True)
    meta['dem'].append({'file': os.path.basename(f), 'url': u, 'sha256': hashlib.sha256(open(f, 'rb').read()).hexdigest()})
bb = f'({S},{W},{N},{E})'
Q = {'roads': f'way["highway"~"^(motorway|trunk|primary|secondary|tertiary|unclassified)(_link)?$"]{bb};out geom;',
     'waterways': f'way["waterway"~"^(river|stream|canal)$"]{bb};out geom;', 'water_areas': f'(way["natural"="water"]{bb};relation["natural"="water"]{bb};);out geom;',
     'places': f'node["place"~"^(city|town|suburb|village)$"]{bb};out;'}
for k, v in Q.items():
    f = os.path.join(OD, f'osm_{k}.json')
    if not os.path.exists(f):
        for i in range(6):
            try:
                b = get(('https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter')[i % 2], urllib.parse.urlencode({'data': f'[out:json][timeout:280];{v}'}).encode()); j = json.loads(b)
                assert 'remark' not in j, j.get('remark'); open(f, 'wb').write(b); break
            except Exception as e: print('essai', i+1, k, type(e).__name__, str(e)[:120], flush=True); time.sleep(20)
        else: raise SystemExit(f'OSM {k} : echec')
    j = json.load(open(f, encoding='utf-8')); print('OSM', k, len(j['elements']), 'objets', round(os.path.getsize(f)/1e6, 1), 'Mo', j['osm3s'].get('timestamp_osm_base'), flush=True)
    meta['osm'].append({'file': os.path.basename(f), 'objects': len(j['elements']), 'osm_date': j['osm3s'].get('timestamp_osm_base'), 'query': v})
meta['downloaded'] = f'{datetime.datetime.now():%Y-%m-%d %H:%M}'; json.dump(meta, open(os.path.join(P, '24_Processing_Parameters', '21c_dem_osm_sources.json'), 'w'), indent=2); print('TERMINE')
