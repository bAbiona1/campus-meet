"""Create an offline vector context layer from supplied OSM XML snapshots, not map tiles.
Usage: python tools/build_context.py ../osm-campus.osm ../mont-station.osm ../belfort.osm
Optional regional highways/railways Overpass JSON may be provided with --regional.
This context layer never supplies routing arcs or fills unknown connections.
"""
import argparse,json,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def build(files,regional=None):
 features={}
 for file in files:
  xml=ET.parse(file).getroot();nodes={n.attrib['id']:[float(n.attrib['lon']),float(n.attrib['lat'])] for n in xml.findall('node')}
  for w in xml.findall('way'):
   tags={t.attrib['k']:t.attrib['v'] for t in w.findall('tag')};ids=[n.attrib['ref'] for n in w.findall('nd')]
   if not all(i in nodes for i in ids) or len(ids)<2:continue
   props={'id':w.attrib['id'],'name':tags.get('name',''),'highway':tags.get('highway'),'railway':tags.get('railway'),'landuse':tags.get('landuse'),'natural':tags.get('natural')}
   if not any((props['highway'],props['railway'],props['landuse'],props['natural'])):continue
   polygon=ids[0]==ids[-1] and not props['highway'] and not props['railway']
   features[w.attrib['id']]={'type':'Feature','properties':props,'geometry':{'type':'Polygon' if polygon else 'LineString','coordinates':[[nodes[i] for i in ids]] if polygon else [nodes[i] for i in ids]}}
 if regional:
  for w in json.loads(Path(regional).read_text())['elements']:
   if w.get('geometry'):
    t=w.get('tags',{});features[str(w['id'])]={'type':'Feature','properties':{'id':str(w['id']),'name':t.get('name',''),'highway':t.get('highway'),'railway':t.get('railway')},'geometry':{'type':'LineString','coordinates':[[p['lon'],p['lat']] for p in w['geometry']]}}
 (ROOT/'static/assets/context.geojson').write_text(json.dumps({'type':'FeatureCollection','features':list(features.values())},ensure_ascii=False),encoding='utf-8');print('OSM context features:',len(features))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('files',nargs='+');p.add_argument('--regional');a=p.parse_args();build(a.files,a.regional)
