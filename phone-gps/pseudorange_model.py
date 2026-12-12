#!/usr/bin/env python3
"""Original 2D pseudorange teaching model. Not GNSS/RF data or a GPS receiver.
Distances are arbitrary km. No Earth curvature, atmosphere, satellite motion,
satellite clock/orbit corrections, relativity, multipath, or measurement noise.
Real ordinary 3D GPS solves x,y,z and receiver clock bias (typically >=4 satellites).
Here x,y,b are the three unknowns; use well-spread anchors in a flat diagram.
"""
import json, math

ANCHORS = [(0.,0.), (12.,0.), (12.,10.), (0.,10.)]
TRUTH = (4.,3.)
BIAS_KM = 2.
C_KM_PER_S = 299792.458

def solve_linear(a, b):
    m = [list(row)+[v] for row,v in zip(a,b)]
    n = len(b)
    for col in range(n):
        pivot = max(range(col,n),key=lambda row:abs(m[row][col]))
        m[col],m[pivot]=m[pivot],m[col]
        if abs(m[col][col]) < 1e-12:
            raise ValueError('Singular geometry: cannot resolve these unknowns')
        scale=m[col][col]
        m[col]=[v/scale for v in m[col]]
        for row in range(n):
            if row != col:
                scale=m[row][col]
                m[row]=[v-scale*w for v,w in zip(m[row],m[col])]
    return [row[-1] for row in m]

def fit(anchors,ranges,estimate_bias):
    state=[5.,4.,0.] if estimate_bias else [5.,4.]
    for _ in range(100):
        rows=[]; residual=[]
        for (ax,ay),observed in zip(anchors,ranges):
            dx,dy=state[0]-ax,state[1]-ay
            d=math.hypot(dx,dy)
            rows.append([dx/d,dy/d]+([1.] if estimate_bias else []))
            residual.append(observed-d-(state[2] if estimate_bias else 0.))
        n=len(state)
        normal=[[sum(row[i]*row[j] for row in rows) for j in range(n)] for i in range(n)]
        rhs=[sum(row[i]*r for row,r in zip(rows,residual)) for i in range(n)]
        step=solve_linear(normal,rhs)
        state=[x+dx for x,dx in zip(state,step)]
        if max(abs(v) for v in step)<1e-10: break
    residual=[r-math.hypot(state[0]-a[0],state[1]-a[1])-(state[2] if estimate_bias else 0.) for a,r in zip(anchors,ranges)]
    return {'x_km':state[0],'y_km':state[1],
            'estimated_bias_km':state[2] if estimate_bias else 0.,
            'position_error_km':math.hypot(state[0]-TRUTH[0],state[1]-TRUTH[1]),
            'residual_rms_km':math.sqrt(sum(v*v for v in residual)/len(residual))}

def main():
    geometric=[math.hypot(TRUTH[0]-x,TRUTH[1]-y) for x,y in ANCHORS]
    pseudo=[d+BIAS_KM for d in geometric]
    recovered=fit(ANCHORS,pseudo,True)
    naive=fit(ANCHORS,pseudo,False)
    clean=fit(ANCHORS,geometric,False)
    shifted=fit(ANCHORS,[r+1 for r in pseudo],True)
    assert recovered['position_error_km']<1e-8
    assert abs(recovered['estimated_bias_km']-BIAS_KM)<1e-8
    assert clean['position_error_km']<1e-8
    assert naive['position_error_km']>.1 and naive['residual_rms_km']>1.
    assert shifted['position_error_km']<1e-8 and abs(shifted['estimated_bias_km']-3)<1e-8
    # Distinct third unknown cannot be uniquely resolved from just two ranges.
    try:
        fit(ANCHORS[:2],pseudo[:2],True)
    except ValueError:
        two_anchor_check='rejected_singular_three_unknown_problem'
    else:
        raise AssertionError('Two-anchor underdetermined fit was accepted')
    print(json.dumps({'label':'SIMULATED 2D MODEL — NOT REAL GPS MEASUREMENTS',
      'anchors_km':ANCHORS,'truth_xy_km':TRUTH,'true_bias_km':BIAS_KM,
      'equivalent_clock_bias_microseconds':BIAS_KM/C_KM_PER_S*1e6,
      'geometric_ranges_km':geometric,'pseudoranges_km':pseudo,
      'clean_ranges_no_bias_fit':clean,'incorrect_zero_clock_bias_fit':naive,
      'joint_position_and_clock_fit':recovered,'all_ranges_plus_1_km':shifted,
      'two_anchor_check':two_anchor_check,'assertions':'passed'},indent=2))

if __name__=='__main__': main()
