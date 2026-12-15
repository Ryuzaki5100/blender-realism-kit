import bpy, sys, colorsys
R='/private/tmp/claude-501/s/905589569560/scratchpad/kit-space/projects/noclip-protocol/elements/l0-escalator-atrium/work/renders/round5/'
boxes=[(R+'top_landing.png',(100,150,300,300),'top_landing wall'),(R+'column.png',(950,550,1200,750),'column far wall'),(R+'slot_up.png',(100,350,400,600),'slot_up left wall'),(R+'eye_hall.png',(840,480,980,600),'eye_hall slot face'),(R+'eye_hall.png',(500,780,1000,980),'eye_hall carpet'),(R+'eye_hall.png',(500,30,1020,110),'eye_hall ceiling'),(R+'wall_corner.png',(100,300,900,500),'wall_corner wall'),
('/Users/ryuzaki/roblox/backrooms/.prodev-vault/noclip-protocol-vault/60-lore/_media/level-0/oglevel0.jpg',(470,120,620,300),'oglevel0 right wall'),('/Users/ryuzaki/roblox/backrooms/.prodev-vault/noclip-protocol-vault/60-lore/_media/level-0/oglevel0.jpg',(150,230,350,300),'oglevel0 mid carpet'),('/Users/ryuzaki/roblox/backrooms/.prodev-vault/noclip-protocol-vault/60-lore/_media/level-0/oglevel0.jpg',(130,10,370,40),'oglevel0 ceiling')]
for path,(x0,y0,x1,y1),name in boxes:
    im=bpy.data.images.load(path); w,h=im.size; px=list(im.pixels); c=im.channels
    vals=[]
    for y in range(y0,y1,4):
        yy=h-1-y
        for x in range(x0,x1,4):
            i=(yy*w+x)*c; vals.append(px[i:i+3])
    # image pixels are linear for png? Blender converts sRGB to linear in pixels for non-float? pixels are in scene linear for float; for byte images they are stored as display-encoded? report both
    import statistics as st
    m=[st.median(v[k] for v in vals) for k in range(3)]
    clip=sum(1 for v in vals if max(v)>0.99)/len(vals)
    hh,s,v=colorsys.rgb_to_hsv(*m)
    print('MEAS',name,'rgb',[round(a,3) for a in m],'hue',round(hh*360,1),'sat',round(s,2),'G/R',round(m[1]/max(m[0],1e-6),2),'B/R',round(m[2]/max(m[0],1e-6),2),'clip>0.99',round(clip,2))
