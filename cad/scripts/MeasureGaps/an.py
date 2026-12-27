import csv,collections
r=list(csv.DictReader(open('MeasureGaps/gaps.csv',encoding='utf-8')))
g=collections.OrderedDict()
for x in r: g.setdefault((x['part1'],x['part2']),[]).append(x)
for k,v in g.items():
    print('##',k[0],'|',k[1])
    c=collections.OrderedDict()
    for x in v:
        key=(x['type'][0],x['gap_mm'],x['direction'],x['hole_dia'],x['shaft_dia'],x['axis_offset_mm'])
        a=min(float(x['area1_mm2']),float(x['area2_mm2']))
        n,m=c.get(key,(0,0)); c[key]=(n+1,max(m,a))
    for key,(n,m) in sorted(c.items(),key=lambda t:(t[0][0],t[0][2],float(t[0][1]))): print('  ',*key,'x%d'%n,'minarea',m)
