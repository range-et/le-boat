// SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
// Build the 3-stage nested Love Park wind study (city 64 m -> neighbourhood 4 m -> whole pond 0.5 m)
// in Grasshopper using Hawa's neutral-external BoundarySeries v2 components.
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

var repoRoot = @"C:\Users\range\Desktop\le-boat";
var runName = "west-nested-2026-12-05-v2";
var runDir = Path.Combine(repoRoot, "studies", "love-park", "wind-study", "runs", runName);
Directory.CreateDirectory(runDir);
var ghPath = Path.Combine(runDir, "case.gh");

var asm = AppDomain.CurrentDomain.GetAssemblies().First(a => a.GetName().Name == "Hawa.Grasshopper");
var sharedAsm = AppDomain.CurrentDomain.GetAssemblies().First(a => a.GetName().Name == "Hawa.Shared");
var containsMethod = sharedAsm.GetType("Hawa.Shared.MeshContainment").GetMethod("Contains");

// Close previous copy of this GH document if already open
var prevMetaPath = Path.Combine(runDir, "active-nested-document.json");
if (File.Exists(prevMetaPath))
{
    try
    {
        var prevId = Guid.Parse(JsonNode.Parse(File.ReadAllText(prevMetaPath))["gh_document_id"].GetValue<string>());
        var prevDoc = Grasshopper.Instances.DocumentServer.FirstOrDefault(d => d.DocumentID == prevId);
        if (prevDoc != null) Grasshopper.Instances.DocumentServer.RemoveDocument(prevDoc);
    }
    catch { }
}

// Parse closed building blocks from studies/love-park/exports/wind_buildings.obj
var vertices = new List<Point3d>();
var groups = new List<(string name, List<int[]> faces)>();
foreach (var line in File.ReadLines(Path.Combine(repoRoot, "studies", "love-park", "exports", "wind_buildings.obj")))
{
    var s = line.Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries);
    if (s.Length == 0) continue;
    if (s[0] == "o") groups.Add((s[1], new List<int[]>()));
    else if (s[0] == "v") vertices.Add(new Point3d(
        double.Parse(s[1], CultureInfo.InvariantCulture),
        double.Parse(s[2], CultureInfo.InvariantCulture),
        double.Parse(s[3], CultureInfo.InvariantCulture)));
    else if (s[0] == "f") groups[groups.Count - 1].faces.Add(s.Skip(1).Select(v => int.Parse(v.Split('/')[0]) - 1).ToArray());
}

var allBuildings = new List<(string name, Mesh mesh, BoundingBox bb)>();
foreach (var group in groups)
{
    var ids = group.faces.SelectMany(f => f).Distinct().ToArray();
    var m = new Mesh();
    var remap = new Dictionary<int, int>(ids.Length);
    foreach (int id in ids) remap[id] = m.Vertices.Add(vertices[id]);
    foreach (var f in group.faces) m.Faces.AddFace(remap[f[0]], remap[f[1]], remap[f[2]]);
    m.Normals.ComputeNormals();
    m.UnifyNormals();
    if (m.SolidOrientation() < 0) m.Flip(true, true, true);
    if (!m.IsValid || !m.IsClosed) throw new Exception("Invalid building mesh: " + group.name);
    allBuildings.Add((group.name, m, m.GetBoundingBox(true)));
}

var doc = new GH_Document();
doc.FilePath = ghPath;
Grasshopper.Instances.DocumentServer.AddDocument(doc);
Grasshopper.Instances.ActiveCanvas.Document = doc;

T Add<T>(T obj, float x, float y) where T : IGH_DocumentObject
{
    obj.CreateAttributes();
    obj.Attributes.Pivot = new PointF(x, y);
    doc.AddObject(obj, false);
    return obj;
}
GH_Component Comp(string name, float x, float y) =>
    Add((GH_Component)Activator.CreateInstance(asm.GetType("Hawa.Grasshopper." + name + "Component")), x, y);
void Wire(GH_Component a, int o, GH_Component b, int i) => b.Params.Input[i].AddSource(a.Params.Output[o]);
void SetNum(GH_Component c, int i, double v) { var p = (Param_Number)c.Params.Input[i]; p.PersistentData.Clear(); p.SetPersistentData(v); }
void SetInt(GH_Component c, int i, int v) { var p = (Param_Integer)c.Params.Input[i]; p.PersistentData.Clear(); p.SetPersistentData(v); }
void SetTxt(GH_Component c, int i, string v) { var p = (Param_String)c.Params.Input[i]; p.PersistentData.Clear(); p.SetPersistentData(v); }
void SetBool(GH_Component c, int i, bool v) { var p = (Param_Boolean)c.Params.Input[i]; p.PersistentData.Clear(); p.SetPersistentData(v); }
GH_BooleanToggle AddToggle(string label, float x, float y, GH_Component c, int input)
{
    var t = Add(new GH_BooleanToggle(), x, y);
    t.NickName = label;
    t.Value = false;
    c.Params.Input[input].AddSource(t);
    return t;
}
GH_Panel AddPath(string label, string value, float x, float y, GH_Component c, int input)
{
    var p = Add(new GH_Panel(), x, y);
    p.NickName = label;
    p.UserText = value;
    p.Properties.Wrap = true;
    p.Attributes.Bounds = new RectangleF(x, y, 420, 70);
    c.Params.Input[input].AddSource(p);
    return p;
}

// Shared physics: 5 m/s west wind, molecular air viscosity 1.5e-5 m^2/s, density 1.225 kg/m^3, Ma=0.03
var physics = Comp("Physics", 350, -180);
SetNum(physics, 0, 5.0);
SetNum(physics, 1, 1.5e-5);
SetNum(physics, 2, 1.225);
SetNum(physics, 4, 0.03);

var stages = new[]
{
    new {
        Name = "A / city", Key = "city",
        Dx = 64.0, Origin = new Point3d(-3326.616699, -2623.571075, 32.0), Shape = new[] { 174, 95, 43 },
        RefH = 10.0, Steps = 1600, Interval = 50, PlaneZ = 32.0, Probe = new Point3d(0, 0, 32.0)
    },
    new {
        Name = "B / neighbourhood", Key = "neighbourhood",
        Dx = 4.0, Origin = new Point3d(-240.0, -240.0, 2.0), Shape = new[] { 121, 108, 76 },
        RefH = 10.0, Steps = 4200, Interval = 150, PlaneZ = 6.0, Probe = new Point3d(0, 0, 2.0)
    },
    new {
        Name = "C / whole pond", Key = "pond",
        Dx = 0.5, Origin = new Point3d(-45.0, -40.0, 0.25), Shape = new[] { 154, 161, 33 },
        RefH = 4.0, Steps = 4500, Interval = 150, PlaneZ = 1.25, Probe = new Point3d(0, 0, 1.25)
    }
};

var meta = new JsonObject
{
    ["gh_document_id"] = doc.DocumentID.ToString(),
    ["gh_path"] = ghPath,
    ["run_dir"] = runDir,
    ["stages"] = new JsonObject()
};

GH_Component previousRecord = null;
var stageCounts = new List<string>();

for (int s = 0; s < stages.Length; s++)
{
    var st = stages[s];
    float y = s * 1500f;
    var beforeIds = doc.Objects.Select(o => o.InstanceGuid).ToHashSet();
    double dx = st.Dx;
    var o = st.Origin;
    int[] n = st.Shape;

    double xMax = o.X + (n[0] - 1) * dx;
    double yMax = o.Y + (n[1] - 1) * dx;
    double zMax = o.Z + (n[2] - 1) * dx;

    var box = Add(new Param_Box(), 0, y + 160);
    box.NickName = st.Name + " / domain centres";
    box.SetPersistentData(new Box(Plane.WorldXY, new Interval(o.X, xMax), new Interval(o.Y, yMax), new Interval(o.Z, zMax)));
    box.Hidden = true;

    var domain = Comp("Domain", 350, y + 160);
    domain.Hidden = true;
    domain.Params.Input[0].AddSource(box);
    SetNum(domain, 1, dx);
    SetTxt(domain, 2, "meters");

    // Retain only buildings that occupy at least one lattice or 1-cell halo site (subgrid omissions recorded)
    double tol = dx * 1e-5;
    var stageMeshes = new List<(string name, Mesh mesh, int sites)>();
    var omittedSubgrid = new List<string>();
    foreach (var b in allBuildings)
    {
        if (b.bb.Max.X < o.X - dx || b.bb.Min.X > xMax + dx ||
            b.bb.Max.Y < o.Y - dx || b.bb.Min.Y > yMax + dx ||
            b.bb.Max.Z < o.Z - dx || b.bb.Min.Z > zMax + dx)
            continue;
        int i0 = Math.Max(-1, (int)Math.Floor((b.bb.Min.X - o.X) / dx));
        int i1 = Math.Min(n[0], (int)Math.Ceiling((b.bb.Max.X - o.X) / dx));
        int j0 = Math.Max(-1, (int)Math.Floor((b.bb.Min.Y - o.Y) / dx));
        int j1 = Math.Min(n[1], (int)Math.Ceiling((b.bb.Max.Y - o.Y) / dx));
        int k0 = Math.Max(-1, (int)Math.Floor((b.bb.Min.Z - o.Z) / dx));
        int k1 = Math.Min(n[2], (int)Math.Ceiling((b.bb.Max.Z - o.Z) / dx));
        int hits = 0;
        for (int i = i0; i <= i1 && hits == 0; i++)
        for (int j = j0; j <= j1 && hits == 0; j++)
        for (int k = k0; k <= k1 && hits == 0; k++)
        {
            var pt = new Point3d(o.X + i * dx, o.Y + j * dx, o.Z + k * dx);
            if ((bool)containsMethod.Invoke(null, new object[] { b.mesh, b.bb, pt, tol })) hits++;
        }
        if (hits > 0) stageMeshes.Add((b.name, b.mesh, hits));
        else omittedSubgrid.Add(b.name);
    }
    stageCounts.Add($"{st.Key}:{stageMeshes.Count}(omitted:{omittedSubgrid.Count})");

    var geom = Comp("Geometry", 650, y + 200);
    Wire(domain, 0, geom, 0);
    var mp = (Param_Mesh)geom.Params.Input[1];
    mp.PersistentData.Clear();
    foreach (var b in stageMeshes) mp.PersistentData.Append(new GH_Mesh(b.mesh.DuplicateMesh()));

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

    string[] faces = { "x-", "x+", "y-", "y+", "z-", "z+" };
    string[] kinds = s == 0
        ? new[] { "velocity", "open", "periodic", "periodic", "wall", "slip" }
        : new[] { "open", "open", "open", "open", "wall", "open" };
    for (int j = 0; j < 6; j++)
    {
        var patch = Comp("BoundaryPatch", 900, y + 420 + j * 140);
        patch.NickName = faces[j] + " / " + kinds[j];
        SetTxt(patch, 0, faces[j]);
        SetTxt(patch, 1, kinds[j]);
        if (s == 0 && j < 2)
        {
            var vp = (Param_Vector)patch.Params.Input[2];
            vp.PersistentData.Clear();
            vp.SetPersistentData(new Vector3d(j == 0 ? 5.0 : 0.0, 0.0, 0.0));
            SetTxt(patch, 4, "neutral");
        }
        if (kinds[j] == "open") SetTxt(patch, 6, "pressure");
        Wire(patch, 0, neutral, 8);
    }

    GH_Component prepared = neutral;
    if (s == 2)
    {
        // Pond water roughness patch (z0 = 0.0002 m) over traced pond footprint bounds
        var rough = Comp("WallRoughness", 1430, y + 180);
        Wire(neutral, 0, rough, 0);
        var rp = (Param_Rectangle)rough.Params.Input[1];
        rp.PersistentData.Clear();
        rp.SetPersistentData(new Rectangle3d(Plane.WorldXY, new Interval(-29.0, 26.0), new Interval(-24.0, 23.0)));
        SetNum(rough, 2, 0.0002);
        prepared = rough;
    }

    var recordDir = Path.Combine(runDir, st.Key + "-recording");
    var record = Comp("Record", 2350, y + 170);
    record.NickName = st.Name + " / record";
    SetInt(record, 2, st.Steps);
    SetInt(record, 3, st.Interval);
    SetTxt(record, 4, "cuda");
    AddPath(st.Name + " / recording directory", recordDir, 1900, y + 400, record, 1);
    var recToggle = AddToggle(st.Name + " / Record", 2030, y + 590, record, 5);
    var pauseToggle = AddToggle(st.Name + " / Pause", 2030, y + 680, record, 6);

    var stageMeta = new JsonObject
    {
        ["record"] = record.InstanceGuid.ToString(),
        ["record_toggle"] = recToggle.InstanceGuid.ToString(),
        ["pause_toggle"] = pauseToggle.InstanceGuid.ToString(),
        ["recording_dir"] = recordDir,
        ["buildings_count"] = stageMeshes.Count,
        ["omitted_subgrid_count"] = omittedSubgrid.Count
    };

    if (s > 0)
    {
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
    }
    else
    {
        Wire(prepared, 0, record, 0);
    }

    var playback = Comp("Playback", 2630, y + 180);
    Wire(record, 0, playback, 0);
    SetInt(playback, 1, 0);

    var quality = Comp("ResultQuality", 2630, y + 480);
    Wire(record, 2, quality, 0);
    var qp = Add(new GH_Panel(), 2920, y + 420);
    qp.NickName = st.Name + " / numerical quality";
    qp.Attributes.Bounds = new RectangleF(2920, y + 420, 340, 160);
    qp.AddSource(quality.Params.Output[2]);

    var stats = Comp("FlowStatistics", 3250, y + 170);
    Wire(record, 0, stats, 0);
    Wire(playback, 0, stats, 1);
    ((Param_Point)stats.Params.Input[2]).SetPersistentData(st.Probe);
    var sp = Add(new GH_Panel(), 3560, y + 160);
    sp.NickName = st.Name + " / sampling quality";
    sp.Attributes.Bounds = new RectangleF(3560, y + 160, 370, 250);
    sp.AddSource(stats.Params.Output[3]);

    var color = Comp("ColorMap", 2620, y + 800);
    SetNum(color, 2, 8.0);
    var plane = Comp("PlaneField", 2930, y + 200);
    Wire(playback, 0, plane, 0);
    Wire(color, 0, plane, 4);
    ((Param_Rectangle)plane.Params.Input[1]).SetPersistentData(
        new Rectangle3d(new Plane(new Point3d(o.X, o.Y, st.PlaneZ), Vector3d.XAxis, Vector3d.YAxis),
            new Interval(0, (n[0] - 1) * dx), new Interval(0, (n[1] - 1) * dx)));

    var preview = Comp("DomainPreview", 650, y + 500);
    Wire(domain, 0, preview, 0);

    var grp = Add(new GH_Group(), 0, y);
    grp.NickName = st.Name;
    grp.Colour = Color.FromArgb(45, 47, 173, 151);
    foreach (var obj in doc.Objects.Where(z => !beforeIds.Contains(z.InstanceGuid) && z != grp))
        grp.AddObject(obj.InstanceGuid);

    meta["stages"].AsObject()[st.Key] = stageMeta;
    previousRecord = record;
}

foreach (var b in allBuildings) b.mesh.Dispose();

doc.NewSolution(false);
if (!new GH_DocumentIO { Document = doc }.SaveQuiet(ghPath))
    throw new Exception("Failed to save " + ghPath);

File.WriteAllText(Path.Combine(runDir, "active-nested-document.json"),
    meta.ToJsonString(new JsonSerializerOptions { WriteIndented = true }));

Console.WriteLine("Built " + ghPath + " | buildings: " + string.Join(", ", stageCounts));
