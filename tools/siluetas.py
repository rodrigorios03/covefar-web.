import re,sys
p='/home/claude/covefar-web/index.html'; s=open(p).read()
ST='style="fill:none;stroke:var(--ink);stroke-linecap:round;stroke-linejoin:round;stroke-width:%s"'
def wheel(x,y,r):   # knobbly tyre, gap to the arch, five-spoke rim: the spokes are what shows the wheel turning
    import math
    sp=''.join(f'M{x+r*0.2*math.cos(a):.1f} {y+r*0.2*math.sin(a):.1f}L{x+r*0.5*math.cos(a):.1f} {y+r*0.5*math.sin(a):.1f}' for a in [i*2*math.pi/5 for i in range(5)])
    return (f'<circle cx="{x}" cy="{y}" r="{r+7}" class="hub"/><g class="wh" style="transform-origin:{x}px {y}px"><circle cx="{x}" cy="{y}" r="{r-3}"/>'
            f'<circle cx="{x}" cy="{y}" r="{r-2}" style="fill:none;stroke:var(--ink);stroke-width:5;stroke-dasharray:6 4.5"/>'
            f'<circle cx="{x}" cy="{y}" r="{r*0.56:.0f}" class="hub"/><circle cx="{x}" cy="{y}" r="{r*0.14:.0f}"/><path d="{sp}" style="fill:none;stroke:var(--ink);stroke-width:{r*0.2:.0f};stroke-linecap:round"/></g>')
def mwheel(x,y,r):
    import math
    sp=''.join(f'M{x} {y}L{x+(r-6)*math.cos(a):.1f} {y+(r-6)*math.sin(a):.1f}' for a in [i*2*math.pi/7 for i in range(7)])
    return (f'<g class="wh" style="transform-origin:{x}px {y}px"><circle cx="{x}" cy="{y}" r="{r-6}" {ST%10}/><circle cx="{x}" cy="{y}" r="{r-2}" style="fill:none;stroke:var(--ink);stroke-width:4;stroke-dasharray:5 4"/>'
            f'<path d="{sp}" {ST%2.5}/><circle cx="{x}" cy="{y}" r="{r*0.3:.0f}"/><circle cx="{x+r*0.17:.1f}" cy="{y}" r="3" class="hub"/></g>')
sym={}
# Polaris RZR: low nose, cage raked back, long sloping rear brace
sym['rzr']=f'''
    <path d="M30 124 40 98 108 88 126 102H230l16-12 56 8 48 12 18 16-2 22-78 10H112l-74-6z"/>
    <path d="M246 92 212 40 142 33 112 88M142 33 56 94M178 37 172 100" {ST%9}/>
    <path d="M140 29 216 36l-4 9-74-7z"/>
    <path d="M150 102 143 60l13-8 10 10 5 40z"/>
    <path d="M216 86 204 70" {ST%7}/>
    <path d="M336 112 358 120l-6 8-22-8z" class="hub"/>
    <path d="M130 108 226 144M232 104 226 144" style="fill:none;stroke:var(--hub, var(--bg));stroke-width:4;stroke-linecap:round"/>
    {wheel(78,146,34)}{wheel(318,146,34)}'''
# Polaris Sportsman: rounded fenders, tube racks, headlight pod on the bars
sym['pquad']=f'''
    <path d="M28 114Q32 86 86 84q34 0 50 14l14-14 74-6q20-18 38-12l14 20q24-8 54-2 36 8 42 36l-12 4q-20-24-54-26-30 2-44 26l-12 26H140l-12-28q-16-22-42-22-34 0-46 18z"/>
    <path d="M26 72H120M44 72l4 14M104 72v14M286 66l84 2M300 67v14M356 68l2 16M262 70 246 36l-22 2M372 116l14 4v18l-18 12" {ST%7}/>
    <path d="M248 42 278 46l-2 18-24-4z"/>
    {wheel(86,142,38)}{wheel(306,142,38)}'''
# CFMOTO ZFORCE: squarer cage with a full roof, cargo box behind the seats, angular nose
sym['zforce']=f'''
    <path d="M36 150 38 100 126 96v16H230l12-18 54 2 60 18 12 18-4 20-82 10H116z"/>
    <path d="M244 96 226 38H130L124 98M130 38 84 100M178 38V112" {ST%9}/>
    <path d="M122 30H232l-4 12H126z"/>
    <path d="M152 112 146 66l14-8 10 10 4 44z"/>
    <path d="M214 96 202 80" {ST%7}/>
    <path d="M330 112 356 122l-4 8-26-10z" class="hub"/>
    <path d="M132 118H228V148H132z" style="fill:none;stroke:var(--hub, var(--bg));stroke-width:4;stroke-linejoin:round"/>
    <path d="M44 106H116" style="fill:none;stroke:var(--hub, var(--bg));stroke-width:4"/>
    {wheel(84,147,33)}{wheel(312,147,33)}'''
# CFMOTO CFORCE: angular fenders, plate racks, handguards
sym['cquad']=f'''
    <path d="M26 118 40 88 96 80l36 16 16-14 70-6 22-20 28 6 12 22 50-8 46 20 4 18-28-2-26-14-36 2-28 28-12 26H142l-16-30-22-22H62l-20 20z"/>
    <path d="M28 66H120v8H28zM290 60l84 2v8l-84-2z"/>
    <path d="M46 74l4 12M102 74v10M304 68v12M358 70l2 16M262 64 248 36M378 114l10 6-2 18-18 12" {ST%7}/>
    <path d="M228 26 258 30l-4 16-28-4z"/>
    {wheel(86,143,37)}{wheel(306,143,37)}'''
# CFMOTO 450MT: trail bike, tall screen, beak, 21-inch front wheel, high exhaust
sym['moto']=f'''
    <path d="M150 86 196 80l30-16 36-4 22 12 16-4 20 10-28 12-22 20-34 14-46 2-30-12z"/>
    <path d="M262 62 270 28h9l9 44z"/>
    <path d="M86 78 128 82l32 10 32-10 6 10-34 18-66-10z"/>
    <path d="M176 116h76l-10 40-52 4-20-20z"/>
    <path d="M94 104 152 112l2 12-64-6z"/>
    <path d="M276 72 318 140M276 64 258 50M192 140 82 144M56 72 100 80M100 98 180 130" {ST%9}/>
    <path d="M286 104q30-14 56 6l-6 8q-22-16-46-4z"/>
    {mwheel(82,144,36)}{mwheel(318,140,40)}'''
def split(v):
    i=v.index('<circle cx', v.index('{W}')) if '{W}' in v else None
    return v
import re as _re
def parts(v):
    m=_re.search(r'<circle cx="\d+" cy="\d+" r="\d+" class="hub"/><g class="wh"|<g class="wh"', v)
    return v[:m.start()], v[m.start():]
def inline(k):
    b,w=parts(sym[k])
    return f'<g class="pitch"><g class="bob">{b}</g></g>{w}'

