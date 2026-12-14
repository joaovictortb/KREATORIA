import os, shutil, json
P = ("01a_0 01b_1 01c_2 01d_1 02a_r1 02b_x2 02c_2 03a_1 03b_0 03c_0 03d_=02c_0 04b2_0 05a_r0 05b_r2 06a_1 06b_1 06c_0 "
     "07a_0 07b_r3 07c_0 08a_1 08b_0 08c_1 09a_1 09b_2 09c_r4 09d_r1 10a_2 10b_0 10c_2 10d_1 11a_2 11b_2 11c_0 "
     "12a_r3 12b_1 12c_2 13a_0 13b_2 13c_r4").split()
names = []
for p in P:
    code, v = p.split('_', 1)
    if v.startswith('='):
        src = 'v_' + v[1:]
    elif v[0] in 'rx':
        src = 'v_%s%s_%s' % (code, v[0], v[1:])
    else:
        src = 'v_%s_%s' % (code, v)
    shutil.copyfile('cand/%s.png' % src, 'img/v_%s.png' % code)
    names.append('v_' + code)
json.dump([
    ["v_10b", "shepherds walking slowly with their donkeys across the desert toward distant pyramids, legs stepping, robes fluttering, dust blowing, camera still, cinematic"],
    ["v_13c", "a family walking slowly away from the camera along a path toward the sunrise, veils and robes fluttering in the wind, grass swaying, camera still, cinematic"],
], open('jobs3.json', 'w'))
print(' '.join(names + ['v_s4b', 'v_s4c', 'v_s4d']))
os.system('python depth.py ' + ' '.join(names))
