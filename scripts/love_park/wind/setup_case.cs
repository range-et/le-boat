// SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
// Run through Rhino MCP. Open a new GH definition and preserve existing documents.
using System.IO;
using System.Globalization;
using System.Text.Json.Nodes;
using Grasshopper.Kernel;
using Grasshopper.Kernel.Types;
using Grasshopper.Kernel.Parameters;
using Grasshopper.Kernel.Special;
using Rhino.Geometry;
var root = "/Users/r2d2/Desktop/le-boat";
var settings = JsonNode.Parse(File.ReadAllText(root+"/studies/love-park/wind-study/active-case.json")).AsObject();
string name = settings["name"].GetValue<string>();
double dx=settings["cell_m"].GetValue<double>();
double angle=settings["flow_angle_deg"].GetValue<double>()*Math.PI/180;
var ex=new Vector3d(Math.Cos(angle),Math.Sin(angle),0);var ey=new Vector3d(-Math.Sin(angle),Math.Cos(angle),0);
var frame=new Plane(Point3d.Origin,ex,ey);
var box=new Box(frame,new Interval(-600,1080),new Interval(-600,600),new Interval(0,600));
var origin=box.PointAt(0,0,0);int nx=(int)Math.Ceiling(1680/dx)+1,ny=(int)Math.Ceiling(1200/dx)+1,nz=(int)Math.Ceiling(600/dx)+1;
var asm=AppDomain.CurrentDomain.GetAssemblies().First(a=>a.GetName().Name=="Hawa.Grasshopper");
var contains=AppDomain.CurrentDomain.GetAssemblies().First(a=>a.GetName().Name=="Hawa.Shared").GetType("Hawa.Shared.MeshContainment").GetMethod("Contains");
var vertices=new List<Point3d>();var groups=new List<(string name,List<int[]> faces)>();
foreach(var line in File.ReadLines(root+"/studies/love-park/exports/wind_buildings.obj")) {
 var s=line.Split(new[]{' '},StringSplitOptions.RemoveEmptyEntries);if(s.Length==0)continue;
 if(s[0]=="o") groups.Add((s[1],new List<int[]>()));
 else if(s[0]=="v") vertices.Add(new Point3d(double.Parse(s[1],CultureInfo.InvariantCulture),double.Parse(s[2],CultureInfo.InvariantCulture),double.Parse(s[3],CultureInfo.InvariantCulture)));
 else if(s[0]=="f") groups.Last().faces.Add(s.Skip(1).Select(v=>int.Parse(v.Split('/')[0])-1).ToArray());
}
var meshes=new List<Mesh>();var included=new JsonArray();var excluded=new JsonArray();
foreach(var group in groups) {
 var ids=group.faces.SelectMany(f=>f).Distinct().ToArray();var bb=new BoundingBox(ids.Select(i=>vertices[i]));
 if(Math.Sqrt(bb.Center.X*bb.Center.X+bb.Center.Y*bb.Center.Y)>420)continue;
 var m=new Mesh();var remap=new Dictionary<int,int>();foreach(int id in ids)remap[id]=m.Vertices.Add(vertices[id]);
 foreach(var f in group.faces)m.Faces.AddFace(remap[f[0]],remap[f[1]],remap[f[2]]);
 m.Normals.ComputeNormals();m.UnifyNormals();if(m.SolidOrientation()<0)m.Flip(true,true,true);
 if(!m.IsValid||!m.IsClosed)throw new Exception("Invalid mesh: "+group.name);
 var corners=bb.GetCorners();double[] xx=corners.Select(p=>(Vector3d)p*ex).ToArray(),yy=corners.Select(p=>(Vector3d)p*ey).ToArray();
 bool found=false;int positive=0;
 for(int i=Math.Max(0,(int)Math.Ceiling((xx.Min()+600)/dx));i<=Math.Min(nx-1,(int)Math.Floor((xx.Max()+600)/dx));i++)
 for(int j=Math.Max(0,(int)Math.Ceiling((yy.Min()+600)/dx));j<=Math.Min(ny-1,(int)Math.Floor((yy.Max()+600)/dx));j++)
 for(int k=1;k<=Math.Min(nz-1,(int)Math.Floor(bb.Max.Z/dx));k++) {
  var p=origin+i*dx*ex+j*dx*ey+k*dx*Vector3d.ZAxis;
  if((bool)contains.Invoke(null,new object[]{m,bb,p,dx*1e-5})){positive++;found=true;}
 }
 var item=new JsonObject{["name"]=group.name,["above_ground_solid_sites"]=positive,["height_m"]=bb.Max.Z};
 if(found){meshes.Add(m);included.Add(item);}else{excluded.Add(item);m.Dispose();}
}
var doc=new GH_Document();doc.FilePath=root+"/studies/love-park/wind-study/runs/"+name+"/case.gh";
Grasshopper.Instances.DocumentServer.AddDocument(doc);Grasshopper.Instances.ActiveCanvas.Document=doc;
GH_Component Node(string type,float x,float y){var c=(GH_Component)Activator.CreateInstance(asm.GetType("Hawa.Grasshopper."+type));c.CreateAttributes();c.Attributes.Pivot=new System.Drawing.PointF(x,y);doc.AddObject(c,false);return c;}
void Num(GH_Component c,int i,double v){var p=(Param_Number)c.Params.Input[i];p.PersistentData.Clear();p.PersistentData.Append(new GH_Number(v));}
void Int(GH_Component c,int i,int v){var p=(Param_Integer)c.Params.Input[i];p.PersistentData.Clear();p.PersistentData.Append(new GH_Integer(v));}
void Text(GH_Component c,int i,string v){var p=(Param_String)c.Params.Input[i];p.PersistentData.Clear();p.PersistentData.Append(new GH_String(v));}
void Bool(GH_Component c,int i,bool v){var p=(Param_Boolean)c.Params.Input[i];p.PersistentData.Clear();p.PersistentData.Append(new GH_Boolean(v));}
var domain=Node("DomainComponent",100,150);var bp=(Param_Box)domain.Params.Input[0];bp.PersistentData.Clear();bp.PersistentData.Append(new GH_Box(box));Num(domain,1,dx);Text(domain,2,"meters");
var geometry=Node("GeometryComponent",360,150);geometry.Params.Input[0].AddSource(domain.Params.Output[0]);var mp=(Param_Mesh)geometry.Params.Input[1];mp.PersistentData.Clear();foreach(var m in meshes)mp.PersistentData.Append(new GH_Mesh(m));
var physics=Node("PhysicsComponent",360,350);Num(physics,0,5);Num(physics,1,settings["effective_viscosity_m2_s"].GetValue<double>());Num(physics,2,1.225);Text(physics,3,"smagorinsky");Num(physics,4,.08);
var boundary=Node("BoundariesComponent",360,550);Text(boundary,2,"slip");Text(boundary,3,"slip");
var ccase=Node("CaseComponent",620,200);ccase.Params.Input[0].AddSource(domain.Params.Output[0]);ccase.Params.Input[1].AddSource(geometry.Params.Output[0]);ccase.Params.Input[2].AddSource(physics.Params.Output[0]);ccase.Params.Input[3].AddSource(boundary.Params.Output[0]);
var solve=Node("SolveComponent",850,200);solve.Params.Input[0].AddSource(ccase.Params.Output[0]);Text(solve,1,"mps");Int(solve,2,settings["target_steps"].GetValue<int>());
var run=new GH_BooleanToggle();run.CreateAttributes();run.Attributes.Pivot=new System.Drawing.PointF(650,450);run.NickName="Run wind study";run.Value=false;doc.AddObject(run,false);solve.Params.Input[3].AddSource(run);
var checkpoint=Node("CheckpointComponent",1150,200);checkpoint.Params.Input[0].AddSource(solve.Params.Output[0]);Text(checkpoint,1,root+"/studies/love-park/wind-study/runs/"+name+"/fields.npz");Text(checkpoint,2,"export");
var slice=Node("SliceComponent",1150,400);slice.Params.Input[0].AddSource(solve.Params.Output[0]);Int(slice,2,1);
var sample=Node("SampleComponent",1150,650);sample.Params.Input[0].AddSource(solve.Params.Output[0]);var pts=(Param_Point)sample.Params.Input[1];pts.PersistentData.Clear();for(int i=-20;i<=20;i++)for(int j=-20;j<=20;j++)pts.PersistentData.Append(new GH_Point(new Point3d(i*dx,j*dx,dx)));
slice.Locked=true;sample.Locked=true;
var note=new GH_Panel();note.CreateAttributes();note.Attributes.Pivot=new System.Drawing.PointF(50,700);note.UserText="EXPLORATORY wind study. Uniform 5 m/s inlet. Effective viscosity differs from air. Flat no-slip ground. No waves or trees. Lowest sample height: "+dx+" m. Compare directions at equal physical time.";doc.AddObject(note,false);
var runDir=root+"/studies/love-park/wind-study/runs/"+name;Directory.CreateDirectory(runDir);
var manifest=new JsonObject{["case"]=settings.DeepClone(),["gh_document_id"]=doc.DocumentID.ToString(),["rhino_serial"]=(long)__rhino_doc__.RuntimeSerialNumber,["included"]=included,["excluded_subgrid"]=excluded,["shape"]=new JsonArray(nx,ny,nz),["domain_origin_world_m"]=new JsonArray(origin.X,origin.Y,origin.Z),["flow_basis_world"]=new JsonArray(new JsonArray(ex.X,ex.Y,0d),new JsonArray(ey.X,ey.Y,0d),new JsonArray(0d,0d,1d))};
File.WriteAllText(runDir+"/preparation.json",manifest.ToJsonString(new System.Text.Json.JsonSerializerOptions{WriteIndented=true}));
File.WriteAllText(root+"/studies/love-park/wind-study/active-document.json",new JsonObject{["id"]=doc.DocumentID.ToString(),["name"]=name,["run_toggle"]=run.InstanceGuid.ToString(),["solve"]=solve.InstanceGuid.ToString(),["checkpoint"]=checkpoint.InstanceGuid.ToString()}.ToJsonString());
doc.NewSolution(false);Console.WriteLine("Created "+name+" GH "+doc.DocumentID+"; "+meshes.Count+" bodies; "+excluded.Count+" subgrid omissions; "+(nx*ny*nz)+" cells.");
