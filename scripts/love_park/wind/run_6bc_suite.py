# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Run all 6 PCA/K-means Toronto waterfront wind boundary conditions through
3-stage nested Hawa CFD in Rhino Grasshopper (CUDA)."""
from pathlib import Path
import json
import math
import time
import urllib.request
import numpy as np

REPO = Path(__file__).resolve().parents[3]
STUDY = REPO / "studies/love-park/wind-study"
CLIMATE = STUDY / "climate-2020-2024"
SUITE = STUDY / "runs/suite-6bc-2026-12-06"
SUITE.mkdir(parents=True, exist_ok=True)
MCP_URL = "http://localhost:10500/"
_RPC_ID = 100


def run_csharp(script: str, timeout: int = 120) -> str:
    global _RPC_ID
    _RPC_ID += 1
    payload = json.dumps({
        "jsonrpc": "2.0",
        "id": _RPC_ID,
        "method": "tools/call",
        "params": {"name": "run_csharp", "arguments": {"script": script}},
    }).encode("utf-8")
    req = urllib.request.Request(
        MCP_URL,
        data=payload,
        headers={"Content-Type": "application/json", "Accept": "application/json, text/event-stream"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        res = json.loads(resp.read().decode("utf-8"))
    if "error" in res:
        raise RuntimeError(f"MCP error: {res['error']}")
    txt = res["result"]["content"][0]["text"]
    if txt.startswith('{"error"'):
        raise RuntimeError(f"Rhino C# error: {txt}")
    return txt.strip()


def build_case_cs(run_dir: Path, bc: dict, b_bounds: tuple) -> str:
    """Return C# script to close previous docs and build a 3-stage nested GH doc for bc."""
    bx0, bx1, by0, by1 = b_bounds
    b_nx = int(round((bx1 - bx0) / 4.0)) + 1
    b_ny = int(round((by1 - by0) / 4.0)) + 1
    return f'''
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Nodes;
using Grasshopper.Kernel;
using Grasshopper.Kernel.Parameters;
using Grasshopper.Kernel.Special;
using Grasshopper.Kernel.Types;
using Rhino.Geometry;

var repoRoot = @"{REPO}";
var runDir = @"{run_dir}";
Directory.CreateDirectory(runDir);
var ghPath = Path.Combine(runDir, "case.gh");

// Close existing GH documents to keep memory clean between suite cases
foreach (var oldDoc in Grasshopper.Instances.DocumentServer.ToList())
    Grasshopper.Instances.DocumentServer.RemoveDocument(oldDoc);

var asm = AppDomain.CurrentDomain.GetAssemblies().First(a => a.GetName().Name == "Hawa.Grasshopper");
var sharedAsm = AppDomain.CurrentDomain.GetAssemblies().First(a => a.GetName().Name == "Hawa.Shared");
var containsMethod = sharedAsm.GetType("Hawa.Shared.MeshContainment").GetMethod("Contains");

var vertices = new List<Point3d>();
var groups = new List<(string name, List<int[]> faces)>();
foreach (var line in File.ReadLines(Path.Combine(repoRoot, "studies", "love-park", "exports", "wind_buildings.obj")))
{{
    var s = line.Split(new[] {{ ' ' }}, StringSplitOptions.RemoveEmptyEntries);
    if (s.Length == 0) continue;
    if (s[0] == "o") groups.Add((s[1], new List<int[]>()));
    else if (s[0] == "v") vertices.Add(new Point3d(
        double.Parse(s[1], CultureInfo.InvariantCulture),
        double.Parse(s[2], CultureInfo.InvariantCulture),
        double.Parse(s[3], CultureInfo.InvariantCulture)));
    else if (s[0] == "f") groups[groups.Count - 1].faces.Add(s.Skip(1).Select(v => int.Parse(v.Split('/')[0]) - 1).ToArray());
}}

var allBuildings = new List<(string name, Mesh mesh, BoundingBox bb)>();
foreach (var group in groups)
{{
    var ids = group.faces.SelectMany(f => f).Distinct().ToArray();
    var m = new Mesh();
    var remap = new Dictionary<int, int>(ids.Length);
    foreach (int id in ids) remap[id] = m.Vertices.Add(vertices[id]);
    foreach (var f in group.faces) m.Faces.AddFace(remap[f[0]], remap[f[1]], remap[f[2]]);
    m.Normals.ComputeNormals();
    m.UnifyNormals();
    if (m.SolidOrientation() < 0) m.Flip(true, true, true);
    allBuildings.Add((group.name, m, m.GetBoundingBox(true)));
}}

var doc = new GH_Document();
doc.FilePath = ghPath;
Grasshopper.Instances.DocumentServer.AddDocument(doc);
Grasshopper.Instances.ActiveCanvas.Document = doc;

T Add<T>(T obj, float x, float y) where T : IGH_DocumentObject
{{
    obj.CreateAttributes();
    obj.Attributes.Pivot = new PointF(x, y);
    doc.AddObject(obj, false);
    return obj;
}}
GH_Component Comp(string name, float x, float y) =>
    Add((GH_Component)Activator.CreateInstance(asm.GetType("Hawa.Grasshopper." + name + "Component")), x, y);
void Wire(GH_Component a, int o, GH_Component b, int i) => b.Params.Input[i].AddSource(a.Params.Output[o]);
void SetNum(GH_Component c, int i, double v) {{ var p = (Param_Number)c.Params.Input[i]; p.PersistentData.Clear(); p.SetPersistentData(v); }}
void SetInt(GH_Component c, int i, int v) {{ var p = (Param_Integer)c.Params.Input[i]; p.PersistentData.Clear(); p.SetPersistentData(v); }}
void SetTxt(GH_Component c, int i, string v) {{ var p = (Param_String)c.Params.Input[i]; p.PersistentData.Clear(); p.SetPersistentData(v); }}
void SetBool(GH_Component c, int i, bool v) {{ var p = (Param_Boolean)c.Params.Input[i]; p.PersistentData.Clear(); p.SetPersistentData(v); }}
GH_BooleanToggle AddToggle(string label, float x, float y, GH_Component c, int input)
{{
    var t = Add(new GH_BooleanToggle(), x, y); t.NickName = label; t.Value = false;
    c.Params.Input[input].AddSource(t); return t;
}}
GH_Panel AddPath(string label, string value, float x, float y, GH_Component c, int input)
{{
    var p = Add(new GH_Panel(), x, y); p.NickName = label; p.UserText = value; p.Properties.Wrap = true;
    p.Attributes.Bounds = new RectangleF(x, y, 420, 70); c.Params.Input[input].AddSource(p); return p;
}}

double speed = {bc["speed_10m_m_s"]};
double angleRad = {bc["flow_angle_deg"]} * Math.PI / 180.0;
var ex = new Vector3d(Math.Cos(angleRad), Math.Sin(angleRad), 0.0);
var ey = new Vector3d(-Math.Sin(angleRad), Math.Cos(angleRad), 0.0);
var cityPlane = new Plane(Point3d.Origin, ex, ey);

var physics = Comp("Physics", 350, -180);
SetNum(physics, 0, speed);
SetNum(physics, 1, 1.5e-5);
SetNum(physics, 2, 1.225);
SetNum(physics, 4, {0.02 if bc["id"] == "bc6-sw" else 0.03});

var stageDefs = new[]
{{
    new {{
        Name = "A / city", Key = "city", Dx = 64.0,
        Frame = cityPlane,
        Ix = new Interval(-2800.0, -2800.0 + 122.0 * 64.0),
        Iy = new Interval(-2400.0, -2400.0 + 75.0 * 64.0),
        Iz = new Interval(32.0, 32.0 + 39.0 * 64.0),
        Shape = new[] {{ 123, 76, 40 }},
        RefH = 10.0, Steps = 1200, Interval = 50
    }},
    new {{
        Name = "B / neighbourhood", Key = "neighbourhood", Dx = 4.0,
        Frame = Plane.WorldXY,
        Ix = new Interval({bx0:.1f}, {bx1:.1f}),
        Iy = new Interval({by0:.1f}, {by1:.1f}),
        Iz = new Interval(2.0, 242.0),
        Shape = new[] {{ {b_nx}, {b_ny}, 61 }},
        RefH = 10.0, Steps = 3000, Interval = 150
    }},
    new {{
        Name = "C / whole pond", Key = "pond", Dx = 0.5,
        Frame = Plane.WorldXY,
        Ix = new Interval(-31.0, 29.0),
        Iy = new Interval(-26.0, 25.0),
        Iz = new Interval(0.25, 16.25),
        Shape = new[] {{ 121, 103, 33 }},
        RefH = 4.0, Steps = 3000, Interval = 150
    }}
}};

var meta = new JsonObject
{{
    ["gh_document_id"] = doc.DocumentID.ToString(),
    ["gh_path"] = ghPath,
    ["run_dir"] = runDir,
    ["bc_id"] = "{bc["id"]}",
    ["stages"] = new JsonObject()
}};

GH_Component previousRecord = null;
var summaryCounts = new List<string>();

for (int s = 0; s < stageDefs.Length; s++)
{{
    var st = stageDefs[s];
    float y = s * 1500f;
    double dx = st.Dx;
    var domBox = new Box(st.Frame, st.Ix, st.Iy, st.Iz);
    var o = domBox.PointAt(0, 0, 0);
    var ux = st.Frame.XAxis;
    var uy = st.Frame.YAxis;
    var uz = Vector3d.ZAxis;
    int[] n = st.Shape;

    var boxParam = Add(new Param_Box(), 0, y + 160);
    boxParam.NickName = st.Name + " / domain centres";
    boxParam.SetPersistentData(domBox);
    boxParam.Hidden = true;

    var domain = Comp("Domain", 350, y + 160);
    domain.Hidden = true;
    domain.Params.Input[0].AddSource(boxParam);
    SetNum(domain, 1, dx);
    SetTxt(domain, 2, "meters");

    var domBB = domBox.BoundingBox;
    domBB.Inflate(dx * 1.5);
    double tol = dx * 1e-5;
    var kept = new List<Mesh>();
    foreach (var b in allBuildings)
    {{
        if (!BoundingBox.Intersection(domBB, b.bb).IsValid) continue;
        var corners = b.bb.GetCorners();
        double minLx = double.MaxValue, maxLx = double.MinValue;
        double minLy = double.MaxValue, maxLy = double.MinValue;
        foreach (var c in corners)
        {{
            var dvec = c - o;
            double lx = dvec * ux;
            double ly = dvec * uy;
            if (lx < minLx) minLx = lx; if (lx > maxLx) maxLx = lx;
            if (ly < minLy) minLy = ly; if (ly > maxLy) maxLy = ly;
        }}
        int i0 = Math.Max(-1, (int)Math.Floor(minLx / dx)), i1 = Math.Min(n[0], (int)Math.Ceiling(maxLx / dx));
        int j0 = Math.Max(-1, (int)Math.Floor(minLy / dx)), j1 = Math.Min(n[1], (int)Math.Ceiling(maxLy / dx));
        int k0 = Math.Max(-1, (int)Math.Floor((b.bb.Min.Z - o.Z) / dx)), k1 = Math.Min(n[2], (int)Math.Ceiling((b.bb.Max.Z - o.Z) / dx));
        bool hit = false;
        for (int i = i0; i <= i1 && !hit; i++)
        for (int j = j0; j <= j1 && !hit; j++)
        for (int k = k0; k <= k1 && !hit; k++)
        {{
            var pt = o + (i * dx) * ux + (j * dx) * uy + (k * dx) * uz;
            if ((bool)containsMethod.Invoke(null, new object[] {{ b.mesh, b.bb, pt, tol }})) hit = true;
        }}
        if (hit) kept.Add(b.mesh.DuplicateMesh());
    }}
    summaryCounts.Add(st.Key + ":" + kept.Count);

    var geom = Comp("Geometry", 650, y + 200);
    Wire(domain, 0, geom, 0);
    var mp = (Param_Mesh)geom.Params.Input[1];
    mp.PersistentData.Clear();
    foreach (var m in kept) mp.PersistentData.Append(new GH_Mesh(m));

    var setup = Comp("Case", 900, y + 160);
    Wire(domain, 0, setup, 0);
    Wire(geom, 0, setup, 1);
    Wire(physics, 0, setup, 2);

    var neutral = Comp("NeutralPrecursor", 1170, y + 160);
    Wire(setup, 0, neutral, 0);
    SetNum(neutral, 1, st.RefH);
    SetNum(neutral, 2, 0.01);
    SetBool(neutral, 5, true);
    SetNum(neutral, 7, 0.1);

    string[] faces = {{ "x-", "x+", "y-", "y+", "z-", "z+" }};
    string[] kinds = s == 0
        ? new[] {{ "velocity", "open", "periodic", "periodic", "wall", "slip" }}
        : new[] {{ "open", "open", "open", "open", "wall", "open" }};
    for (int j = 0; j < 6; j++)
    {{
        var patch = Comp("BoundaryPatch", 900, y + 420 + j * 140);
        SetTxt(patch, 0, faces[j]);
        SetTxt(patch, 1, kinds[j]);
        if (s == 0 && j < 2)
        {{
            var vp = (Param_Vector)patch.Params.Input[2];
            vp.PersistentData.Clear();
            vp.SetPersistentData(new Vector3d(j == 0 ? speed : 0.0, 0.0, 0.0));
            SetTxt(patch, 4, "neutral");
        }}
        if (kinds[j] == "open") SetTxt(patch, 6, "pressure");
        Wire(patch, 0, neutral, 8);
    }}

    GH_Component prepared = neutral;
    if (s == 2)
    {{
        var rough = Comp("WallRoughness", 1430, y + 180);
        Wire(neutral, 0, rough, 0);
        var rp = (Param_Rectangle)rough.Params.Input[1];
        rp.PersistentData.Clear();
        rp.SetPersistentData(new Rectangle3d(Plane.WorldXY, new Interval(-29.0, 26.0), new Interval(-24.0, 23.0)));
        SetNum(rough, 2, 0.0002);
        prepared = rough;
    }}

    var recordDir = Path.Combine(runDir, st.Key + "-recording");
    var record = Comp("Record", 2350, y + 170);
    record.NickName = st.Name + " / record";
    SetInt(record, 2, st.Steps);
    SetInt(record, 3, st.Interval);
    SetTxt(record, 4, "cuda");
    AddPath(st.Name + " / recording directory", recordDir, 1900, y + 400, record, 1);
    var recToggle = AddToggle(st.Name + " / Record", 2030, y + 590, record, 5);
    AddToggle(st.Name + " / Pause", 2030, y + 680, record, 6);

    var stageMeta = new JsonObject
    {{
        ["geom"] = geom.InstanceGuid.ToString(),
        ["neutral"] = neutral.InstanceGuid.ToString(),
        ["record"] = record.InstanceGuid.ToString(),
        ["record_toggle"] = recToggle.InstanceGuid.ToString(),
        ["recording_dir"] = recordDir,
        ["buildings_count"] = kept.Count
    }};

    if (s > 0)
    {{
        var bcPath = Path.Combine(runDir, st.Key + "-boundary.npz");
        var capture = Comp("BoundaryCapture", 1700, y + 180);
        capture.NickName = st.Name + " / capture";
        Wire(previousRecord, 0, capture, 0);
        Wire(prepared, 0, capture, 1);
        AddPath(st.Name + " / boundary file", bcPath, 1300, y + 440, capture, 2);
        var capToggle = AddToggle(st.Name + " / Capture", 1400, y + 650, capture, 3);
        var attach = Comp("BoundaryData", 2020, y + 150);
        Wire(capture, 1, attach, 0);
        Wire(prepared, 0, attach, 1);
        Wire(attach, 0, record, 0);
        stageMeta["capture"] = capture.InstanceGuid.ToString();
        stageMeta["capture_toggle"] = capToggle.InstanceGuid.ToString();
        stageMeta["boundary_file"] = bcPath;
        stageMeta["boundary_data"] = attach.InstanceGuid.ToString();
    }}
    else
    {{
        Wire(prepared, 0, record, 0);
    }}

    var quality = Comp("ResultQuality", 2630, y + 480);
    Wire(record, 2, quality, 0);
    var qp = Add(new GH_Panel(), 2920, y + 420);
    qp.NickName = st.Name + " / numerical quality";
    qp.AddSource(quality.Params.Output[2]);

    meta["stages"].AsObject()[st.Key] = stageMeta;
    previousRecord = record;
}}

foreach (var b in allBuildings) b.mesh.Dispose();
doc.NewSolution(false);
if (!new GH_DocumentIO {{ Document = doc }}.SaveQuiet(ghPath)) throw new Exception("SaveQuiet failed");
File.WriteAllText(Path.Combine(runDir, "meta.json"), meta.ToJsonString(new JsonSerializerOptions {{ WriteIndented = true }}));
Console.WriteLine("BUILT " + "{bc["id"]}" + " | " + string.Join(", ", summaryCounts));
'''


def find_safe_b_bounds(city_dir: Path, init_bounds=(-200.0, 200.0, -200.0, 200.0)):
    """Check Stage A solid array and trim Stage B XY bounds if any parent solid cube lacks fluid support."""
    mf = json.loads((city_dir / "manifest.json").read_text())
    origin = np.array(mf["case"]["origin"], float)
    basis = np.array(mf["case"].get("basis", np.eye(3)), float)
    dx = float(mf["case"]["dx"])
    with np.load(city_dir / "frame-000000.npz", allow_pickle=False) as f0:
        solid = f0["solid"].astype(bool)
    n = np.array(solid.shape)

    def has_full_support(x0, x1, y0, y1):
        xs = np.arange(x0, x1 + 0.1, 4.0)
        ys = np.arange(y0, y1 + 0.1, 4.0)
        zs = np.array([2.0, 34.0, 66.0, 98.0])
        X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
        world = np.c_[X.ravel(), Y.ravel(), Z.ravel()]
        pts = (world - origin) @ basis.T / dx
        pts[:, 2] = np.maximum(pts[:, 2], 0.0)
        pts = np.clip(pts, 0, n - 1)
        lo = np.floor(pts).astype(int)
        hi = np.minimum(lo + 1, n - 1)
        w = pts - lo
        sup = np.zeros(len(pts))
        for cx in (0, 1):
            ix = hi[:, 0] if cx else lo[:, 0]
            wx = w[:, 0] if cx else (1.0 - w[:, 0])
            for cy in (0, 1):
                iy = hi[:, 1] if cy else lo[:, 1]
                wy = w[:, 1] if cy else (1.0 - w[:, 1])
                for cz in (0, 1):
                    iz = hi[:, 2] if cz else lo[:, 2]
                    wz = w[:, 2] if cz else (1.0 - w[:, 2])
                    sup += wx * wy * wz * (~solid[ix, iy, iz])
        bad = sup < 1e-8
        if not np.any(bad):
            return True, None
        return False, world[bad]

    x0, x1, y0, y1 = init_bounds
    for _ in range(40):
        ok, bad_pts = has_full_support(x0, x1, y0, y1)
        if ok:
            return (x0, x1, y0, y1)
        # Trim the side closest to the bad points (never shrinking past +/- 80 m of pond)
        bx_min, bx_max = bad_pts[:, 0].min(), bad_pts[:, 0].max()
        by_min, by_max = bad_pts[:, 1].min(), bad_pts[:, 1].max()
        margins = [
            (abs(bx_min - x0), "x0"),
            (abs(x1 - bx_max), "x1"),
            (abs(by_min - y0), "y0"),
            (abs(y1 - by_max), "y1"),
        ]
        margins.sort()
        trimmed = False
        for _, side in margins:
            if side == "x0" and x0 < -80: x0 += 8.0; trimmed = True; break
            if side == "x1" and x1 > 80: x1 -= 8.0; trimmed = True; break
            if side == "y0" and y0 < -80: y0 += 8.0; trimmed = True; break
            if side == "y1" and y1 > 80: y1 -= 8.0; trimmed = True; break
        if not trimmed:
            break
    return (x0, x1, y0, y1)


def wait_for_ready(run_dir: Path, stage_key: str, comp_key: str, target_msg: str, timeout_s: int = 420):
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        out = run_csharp(f'''
using System; using System.IO; using System.Linq; using System.Text.Json.Nodes; using Grasshopper.Kernel;
var meta = JsonNode.Parse(File.ReadAllText(@"{run_dir / 'meta.json'}")).AsObject();
var doc = Grasshopper.Instances.DocumentServer.First(d => d.DocumentID == Guid.Parse(meta["gh_document_id"].GetValue<string>()));
var c = (GH_Component)doc.FindObject(Guid.Parse(meta["stages"]["{stage_key}"]["{comp_key}"].GetValue<string>()), true);
Console.WriteLine(c.Message + "||" + string.Join("; ", c.RuntimeMessages(GH_RuntimeMessageLevel.Error)));
''')
        msg, err = out.split("||", 1) if "||" in out else (out, "")
        if msg == target_msg:
            return
        if msg == "failed" or err:
            raise RuntimeError(f"{stage_key}.{comp_key} failed: msg={msg} err={err}")
        time.sleep(4)
    raise TimeoutError(f"Timed out waiting for {stage_key}.{comp_key} == {target_msg}")


def toggle_and_run(run_dir: Path, stage_key: str, toggle_key: str, comp_key: str, start_end=None):
    se_code = ""
    if start_end is not None:
        t_start, t_end = start_end
        se_code = f'''
var pS = (Param_Number)comp.Params.Input[4]; pS.PersistentData.Clear(); pS.SetPersistentData({t_start:.4f});
var pE = (Param_Number)comp.Params.Input[5]; pE.PersistentData.Clear(); pE.SetPersistentData({t_end:.4f});
'''
    run_csharp(f'''
using System; using System.IO; using System.Linq; using System.Text.Json.Nodes;
using Grasshopper.Kernel; using Grasshopper.Kernel.Parameters; using Grasshopper.Kernel.Special;
var meta = JsonNode.Parse(File.ReadAllText(@"{run_dir / 'meta.json'}")).AsObject();
var doc = Grasshopper.Instances.DocumentServer.First(d => d.DocumentID == Guid.Parse(meta["gh_document_id"].GetValue<string>()));
var comp = (GH_Component)doc.FindObject(Guid.Parse(meta["stages"]["{stage_key}"]["{comp_key}"].GetValue<string>()), true);
var tog = (GH_BooleanToggle)doc.FindObject(Guid.Parse(meta["stages"]["{stage_key}"]["{toggle_key}"].GetValue<string>()), true);
{se_code}
tog.Value = true;
tog.ExpireSolution(true);
Console.WriteLine(comp.Message);
''')


def update_b_domain_in_rhino(run_dir: Path, b_bounds: tuple):
    bx0, bx1, by0, by1 = b_bounds
    b_nx = int(round((bx1 - bx0) / 4.0)) + 1
    b_ny = int(round((by1 - by0) / 4.0)) + 1
    run_csharp(f'''
using System; using System.Collections.Generic; using System.Globalization; using System.IO; using System.Linq;
using System.Text.Json.Nodes; using Grasshopper.Kernel; using Grasshopper.Kernel.Parameters; using Grasshopper.Kernel.Types; using Rhino.Geometry;
var meta = JsonNode.Parse(File.ReadAllText(@"{run_dir / 'meta.json'}")).AsObject();
var doc = Grasshopper.Instances.DocumentServer.First(d => d.DocumentID == Guid.Parse(meta["gh_document_id"].GetValue<string>()));
var bBox = doc.Objects.OfType<Param_Box>().First(p => p.NickName == "B / neighbourhood / domain centres");
bBox.PersistentData.Clear();
bBox.SetPersistentData(new Box(Plane.WorldXY, new Interval({bx0:.1f}, {bx1:.1f}), new Interval({by0:.1f}, {by1:.1f}), new Interval(2.0, 242.0)));
var sharedAsm = AppDomain.CurrentDomain.GetAssemblies().First(a => a.GetName().Name == "Hawa.Shared");
var containsMethod = sharedAsm.GetType("Hawa.Shared.MeshContainment").GetMethod("Contains");
var vertices = new List<Point3d>(); var groups = new List<(string name, List<int[]> faces)>();
foreach (var line in File.ReadLines(@"{REPO / 'studies/love-park/exports/wind_buildings.obj'}")) {{
  var s = line.Split(new[]{{' '}}, StringSplitOptions.RemoveEmptyEntries);
  if (s.Length == 0) continue;
  if (s[0] == "o") groups.Add((s[1], new List<int[]>()));
  else if (s[0] == "v") vertices.Add(new Point3d(double.Parse(s[1], CultureInfo.InvariantCulture), double.Parse(s[2], CultureInfo.InvariantCulture), double.Parse(s[3], CultureInfo.InvariantCulture)));
  else if (s[0] == "f") groups[groups.Count - 1].faces.Add(s.Skip(1).Select(v => int.Parse(v.Split('/')[0]) - 1).ToArray());
}}
var bGeom = (GH_Component)doc.FindObject(Guid.Parse(meta["stages"]["neighbourhood"]["geom"].GetValue<string>()), true);
var mp = (Param_Mesh)bGeom.Params.Input[1]; mp.PersistentData.Clear();
double dx = 4.0, tol = dx * 1e-5; var o = new Point3d({bx0:.1f}, {by0:.1f}, 2.0);
foreach (var g in groups) {{
  var ids = g.faces.SelectMany(f => f).Distinct().ToArray();
  var m = new Mesh(); var remap = new Dictionary<int, int>(ids.Length);
  foreach (int id in ids) remap[id] = m.Vertices.Add(vertices[id]);
  foreach (var f in g.faces) m.Faces.AddFace(remap[f[0]], remap[f[1]], remap[f[2]]);
  m.Normals.ComputeNormals(); m.UnifyNormals(); if (m.SolidOrientation() < 0) m.Flip(true, true, true);
  var bb = m.GetBoundingBox(true);
  if (bb.Max.X < {bx0-4:.1f} || bb.Min.X > {bx1+4:.1f} || bb.Max.Y < {by0-4:.1f} || bb.Min.Y > {by1+4:.1f} || bb.Max.Z < -2 || bb.Min.Z > 246) {{ m.Dispose(); continue; }}
  int i0 = Math.Max(-1, (int)Math.Floor((bb.Min.X - o.X) / dx)), i1 = Math.Min({b_nx}, (int)Math.Ceiling((bb.Max.X - o.X) / dx));
  int j0 = Math.Max(-1, (int)Math.Floor((bb.Min.Y - o.Y) / dx)), j1 = Math.Min({b_ny}, (int)Math.Ceiling((bb.Max.Y - o.Y) / dx));
  int k0 = Math.Max(-1, (int)Math.Floor((bb.Min.Z - o.Z) / dx)), k1 = Math.Min(61, (int)Math.Ceiling((bb.Max.Z - o.Z) / dx));
  bool hit = false;
  for (int i = i0; i <= i1 && !hit; i++)
  for (int j = j0; j <= j1 && !hit; j++)
  for (int k = k0; k <= k1 && !hit; k++)
    if ((bool)containsMethod.Invoke(null, new object[] {{ m, bb, new Point3d(o.X + i*dx, o.Y + j*dx, o.Z + k*dx), tol }})) hit = true;
  if (hit) mp.PersistentData.Append(new GH_Mesh(m)); else m.Dispose();
}}
bBox.ExpireSolution(true);
Console.WriteLine("UPDATED_B");
''')
    wait_for_ready(run_dir, "neighbourhood", "geom", "ready", timeout_s=60)
    wait_for_ready(run_dir, "neighbourhood", "neutral", "completed", timeout_s=60)


def save_quality_and_idle(run_dir: Path):
    run_csharp(f'''
using System; using System.IO; using System.Linq; using System.Text.Json; using System.Text.Json.Nodes;
using Grasshopper.Kernel; using Grasshopper.Kernel.Special;
var meta = JsonNode.Parse(File.ReadAllText(@"{run_dir / 'meta.json'}")).AsObject();
var doc = Grasshopper.Instances.DocumentServer.First(d => d.DocumentID == Guid.Parse(meta["gh_document_id"].GetValue<string>()));
var reports = new JsonObject();
foreach (var p in doc.Objects.OfType<GH_Panel>().Where(x => x.NickName.Contains("numerical quality"))) {{
  var txt = string.Join("\\n", p.VolatileData.AllData(true).Select(d => d.ToString()));
  try {{ reports[p.NickName] = JsonNode.Parse(txt); }} catch {{ reports[p.NickName] = txt; }}
}}
File.WriteAllText(@"{run_dir / 'quality-reports.json'}", reports.ToJsonString(new JsonSerializerOptions {{ WriteIndented = true }}));
foreach (var kv in meta["stages"].AsObject()) {{
  var st = kv.Value.AsObject();
  foreach (var tk in new[]{{"record_toggle","capture_toggle"}}) {{
    if (st[tk] != null) ((GH_BooleanToggle)doc.FindObject(Guid.Parse(st[tk].GetValue<string>()), true)).Value = false;
  }}
}}
new GH_DocumentIO {{ Document = doc }}.SaveQuiet(meta["gh_path"].GetValue<string>());
Console.WriteLine("SAVED_IDLE");
''')


def run_one_bc(idx: int, bc: dict):
    run_dir = SUITE / bc["id"]
    pond_mf = run_dir / "pond-recording/manifest.json"
    if pond_mf.exists() and json.loads(pond_mf.read_text()).get("complete") is True:
        print(f"[{idx}/6] {bc['id']} already complete, skipping.", flush=True)
        return

    t_start = time.time()
    print(f"[{idx}/6] Starting {bc['id']} (FROM {bc['compass_from']} {bc['met_from_deg']} deg, V10={bc['speed_10m_m_s']} m/s)...", flush=True)
    # Clean any partial prior attempt
    if run_dir.exists():
        import shutil
        shutil.rmtree(run_dir)

    init_b = (-200.0, 200.0, -200.0, 200.0)
    print("  " + run_csharp(build_case_cs(run_dir, bc, init_b), timeout=180), flush=True)
    for sk in ("city", "neighbourhood", "pond"):
        wait_for_ready(run_dir, sk, "geom", "ready", timeout_s=90)
        wait_for_ready(run_dir, sk, "neutral", "completed", timeout_s=90)

    # Stage A: City
    toggle_and_run(run_dir, "city", "record_toggle", "record")
    wait_for_ready(run_dir, "city", "record", "completed", timeout_s=300)
    a_mf = json.loads((run_dir / "city-recording/manifest.json").read_text())
    t_a1 = float(a_mf["frames"][-1]["time"])
    print(f"  Stage A done ({len(a_mf['frames'])} frames, t={t_a1:.1f}s, elapsed={time.time()-t_start:.0f}s)", flush=True)

    # Check Stage B parent support and trim if needed
    safe_b = find_safe_b_bounds(run_dir / "city-recording", init_b)
    if safe_b != init_b:
        print(f"  Trimming Stage B bounds to {safe_b} for 100% parent fluid support...", flush=True)
        update_b_domain_in_rhino(run_dir, safe_b)

    # Stage B Capture + Record
    toggle_and_run(run_dir, "neighbourhood", "capture_toggle", "capture", start_end=(0.5 * t_a1, t_a1))
    wait_for_ready(run_dir, "neighbourhood", "capture", "completed", timeout_s=120)
    wait_for_ready(run_dir, "neighbourhood", "boundary_data", "completed", timeout_s=60)
    toggle_and_run(run_dir, "neighbourhood", "record_toggle", "record")
    wait_for_ready(run_dir, "neighbourhood", "record", "completed", timeout_s=420)
    b_mf = json.loads((run_dir / "neighbourhood-recording/manifest.json").read_text())
    t_b1 = float(b_mf["frames"][-1]["time"])
    print(f"  Stage B done ({len(b_mf['frames'])} frames, t={t_b1:.1f}s, elapsed={time.time()-t_start:.0f}s)", flush=True)

    # Stage C Capture + Record
    toggle_and_run(run_dir, "pond", "capture_toggle", "capture", start_end=(0.5 * t_b1, t_b1))
    wait_for_ready(run_dir, "pond", "capture", "completed", timeout_s=120)
    wait_for_ready(run_dir, "pond", "boundary_data", "completed", timeout_s=60)
    toggle_and_run(run_dir, "pond", "record_toggle", "record")
    wait_for_ready(run_dir, "pond", "record", "completed", timeout_s=420)
    c_mf = json.loads((run_dir / "pond-recording/manifest.json").read_text())
    t_c1 = float(c_mf["frames"][-1]["time"])
    save_quality_and_idle(run_dir)
    print(f"  Stage C done ({len(c_mf['frames'])} frames, t={t_c1:.2f}s) | TOTAL {bc['id']}: {time.time()-t_start:.0f}s", flush=True)


def main():
    climate = json.loads((CLIMATE / "wind-rose-summary.json").read_text())
    bcs = climate["boundary_conditions"]
    for idx, bc in enumerate(bcs, start=1):
        run_one_bc(idx, bc)
    print("ALL 6 BOUNDARY CONDITIONS COMPLETED!", flush=True)


if __name__ == "__main__":
    main()
