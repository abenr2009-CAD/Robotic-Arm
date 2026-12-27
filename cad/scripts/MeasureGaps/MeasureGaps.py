# Read-only: measures gaps between facing surfaces of neighbouring parts.
# It never modifies or saves the design; it only writes gaps.csv beside this file.
import adsk.core, adsk.fusion, traceback, os, csv

LIMIT = 0.2        # cm: report gaps up to 2 mm
TOL = 0.0005       # cm: 0.005 mm
MIN_AREA = 0.02    # cm^2: skip faces under 2 mm^2
EXPECTED_DOC = 'V3 flush servo seats'


def run(context):
    app = adsk.core.Application.get()
    ui = app.userInterface
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gaps.csv')
    try:
        if EXPECTED_DOC not in app.activeDocument.name:
            ui.messageBox('Active document is "%s"; open V3 flush servo seats first.' % app.activeDocument.name)
            return
        root = adsk.fusion.Design.cast(app.activeProduct).rootComponent
        mm = app.measureManager
        parts = []
        for occ in root.allOccurrences:
            for body in occ.bRepBodies:
                if not body.isSolid:
                    continue
                faces = []
                for f in body.faces:
                    if f.area < MIN_AREA:
                        continue
                    g = f.geometry
                    ok, n = f.evaluator.getNormalAtPoint(f.pointOnFace)
                    if not ok:
                        continue
                    n.normalize()
                    if g.surfaceType == adsk.core.SurfaceTypes.PlaneSurfaceType:
                        faces.append(('P', f, n, None, None, None, f.boundingBox))
                    elif g.surfaceType == adsk.core.SurfaceTypes.CylinderSurfaceType:
                        axis = g.axis.copy()
                        axis.normalize()
                        v = g.origin.vectorTo(f.pointOnFace)
                        k = v.dotProduct(axis)
                        radial = adsk.core.Vector3D.create(v.x - k * axis.x, v.y - k * axis.y, v.z - k * axis.z)
                        convex = radial.dotProduct(n) > 0
                        faces.append(('C', f, n, axis, g, convex, f.boundingBox))
                parts.append((occ.name, body.name, body.boundingBox, faces))

        def near(a, b):
            return all(getattr(a.minPoint, c) - LIMIT <= getattr(b.maxPoint, c) and
                       getattr(b.minPoint, c) - LIMIT <= getattr(a.maxPoint, c) for c in 'xyz')

        rows = []
        for i in range(len(parts)):
            for j in range(i + 1, len(parts)):
                A, B = parts[i], parts[j]
                if A[0] == B[0] or not near(A[2], B[2]):
                    continue
                for fa in A[3]:
                    for fb in B[3]:
                        if fa[0] != fb[0] or not near(fa[6], fb[6]):
                            continue
                        if fa[0] == 'P':
                            if fa[2].dotProduct(fb[2]) > -0.9999:
                                continue
                            gap = fa[1].pointOnFace.vectorTo(fb[1].pointOnFace).dotProduct(fa[2])
                            if gap < -TOL or gap > LIMIT:
                                continue
                            # The faces must really face each other, not just share a direction.
                            if mm.measureMinimumDistance(fa[1], fb[1]).value > gap + TOL:
                                continue
                            n = fa[2]
                            rows.append(['plane', A[0], A[1], B[0], B[1], round(gap * 10, 3),
                                         '%.2f %.2f %.2f' % (n.x, n.y, n.z),
                                         round(fa[1].area * 100, 1), round(fb[1].area * 100, 1), '', '', ''])
                        else:
                            if fa[5] == fb[5] or abs(fa[3].dotProduct(fb[3])) < 0.9999:
                                continue
                            hole, shaft = (fb, fa) if fa[5] else (fa, fb)
                            clear = hole[4].radius - shaft[4].radius
                            if clear < -0.05 or clear > LIMIT:
                                continue
                            v = hole[4].origin.vectorTo(shaft[4].origin)
                            k = v.dotProduct(hole[3])
                            off = max(v.length ** 2 - k * k, 0) ** 0.5
                            if off > LIMIT:
                                continue
                            d = mm.measureMinimumDistance(fa[1], fb[1]).value
                            if d > LIMIT:
                                continue
                            x = hole[3]
                            rows.append(['cylinder', A[0], A[1], B[0], B[1], round(clear * 10, 3),
                                         '%.2f %.2f %.2f' % (x.x, x.y, x.z),
                                         round(fa[1].area * 100, 1), round(fb[1].area * 100, 1),
                                         round(hole[4].radius * 20, 3), round(shaft[4].radius * 20, 3),
                                         round(off * 10, 3)])
        with open(out, 'w', newline='', encoding='utf-8') as fh:
            w = csv.writer(fh)
            w.writerow(['type', 'part1', 'body1', 'part2', 'body2', 'gap_mm', 'direction',
                        'area1_mm2', 'area2_mm2', 'hole_dia', 'shaft_dia', 'axis_offset_mm'])
            w.writerows(rows)
        ui.messageBox('Measured %d facing pairs.\nSaved to %s' % (len(rows), out))
    except Exception:
        ui.messageBox('Failed:\n' + traceback.format_exc())
