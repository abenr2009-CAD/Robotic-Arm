# Widens the 5.0 mm servo-shaft hole in Wrist and Hand to 5.3 mm, in the V3 assembly
# and in the two separate part files. Finds every hole before changing anything,
# checks each result, and saves a file only when its checks pass.
import adsk.core, adsk.fusion, traceback, os, math

ASSEMBLY = 'ROBO ARM - V3 flush servo seats'
OLD_R, NEW_R = 0.25, 0.265                    # cm
TARGETS = {'Wrist': 0.25, 'Hand': 0.10}       # hole depth, cm
NOTE = 'Servo shaft hole opened from 5.0 to 5.3 mm'


def holes(bodies, radius, depth):
    found = []
    for b in bodies:
        for f in b.faces:
            g = f.geometry
            if g.surfaceType != adsk.core.SurfaceTypes.CylinderSurfaceType or abs(g.radius - radius) > 1e-4:
                continue
            if abs(f.area - 2 * math.pi * radius * depth) > 0.005:
                continue
            ok, n = f.evaluator.getNormalAtPoint(f.pointOnFace)
            axis = g.axis.copy(); axis.normalize()
            v = g.origin.vectorTo(f.pointOnFace)
            k = v.dotProduct(axis)
            r = adsk.core.Vector3D.create(v.x - k * axis.x, v.y - k * axis.y, v.z - k * axis.z)
            if ok and r.dotProduct(n) < 0:    # normal points at the axis: a hole, not a shaft
                found.append((b, f))
    return found


def only(bodies, radius, name, where):
    h = holes(bodies, radius, TARGETS[name])
    if len(h) != 1:
        raise RuntimeError('%s in %s: expected 1 matching hole, found %d' % (name, where, len(h)))
    return h[0]


def solid_bodies(root):
    out = [b for b in root.bRepBodies if b.isSolid]
    for o in root.allOccurrences:
        out += [b for b in o.component.bRepBodies if b.isSolid]
    return out


def widen(comp, bodies, name, where, log):
    body, face = only(bodies, OLD_R, name, where)
    before = body.volume
    feats = comp.features.offsetFacesFeatures
    feat = feats.add(feats.createInput([face], adsk.core.ValueInput.createByString('-0.15 mm')))
    if feat:
        feat.name = 'Shaft hole 5.3 mm'
    body2, _ = only(bodies, NEW_R, name, where)
    removed = before - body2.volume
    expected = math.pi * (NEW_R ** 2 - OLD_R ** 2) * TARGETS[name]
    log.append('%s / %s: hole now 5.3 mm, removed %.3f mm3 (expected %.3f)' % (where, name, removed * 1000, expected * 1000))
    if abs(removed - expected) > 0.0002:
        raise RuntimeError('Unexpected volume change, not saved. ' + log[-1])


def run(context):
    app = adsk.core.Application.get()
    ui = app.userInterface
    log = []
    try:
        doc = app.activeDocument
        if not doc.name.startswith(ASSEMBLY):
            raise RuntimeError('Active document is ' + doc.name)
        if doc.isModified:
            raise RuntimeError('V3 already has unsaved changes; stopped without touching anything.')
        root = adsk.fusion.Design.cast(app.activeProduct).rootComponent
        comps = {}
        for o in root.allOccurrences:
            if o.component.name in TARGETS:
                comps[o.component.name] = o.component
        files = {}
        for df in doc.dataFile.parentFolder.parentFolder.dataFiles:
            for n in TARGETS:
                if df.name == 'V3 - ' + n:
                    files[n] = df
        if len(comps) != 2 or len(files) != 2:
            raise RuntimeError('Missing: components %s, files %s' % (list(comps), list(files)))

        parts = {}
        for n in TARGETS:
            only(comps[n].bRepBodies, OLD_R, n, 'V3')
            parts[n] = app.documents.open(files[n], True)
            r = adsk.fusion.Design.cast(parts[n].products.itemByProductType('DesignProductType')).rootComponent
            only(solid_bodies(r), OLD_R, n, 'part file')
        log.append('All four holes found before editing.')

        doc.activate()
        for n in TARGETS:
            widen(comps[n], comps[n].bRepBodies, n, 'V3', log)
        log.append('V3 saved: %s' % doc.save(NOTE + ' in Wrist and Hand'))

        for n in TARGETS:
            parts[n].activate()
            r = adsk.fusion.Design.cast(app.activeProduct).rootComponent
            bodies = solid_bodies(r)
            comp = only(bodies, OLD_R, n, 'part file')[0].parentComponent
            widen(comp, bodies, n, 'part file', log)
            log.append('V3 - %s saved: %s' % (n, parts[n].save(NOTE)))
        doc.activate()
    except Exception:
        log.append('STOPPED:\n' + traceback.format_exc())
    text = '\n'.join(log)
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'log.txt'), 'w', encoding='utf-8') as fh:
        fh.write(text)
    ui.messageBox(text)
