// SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
// Nonblocking controls for this task's GH document only.
using System.IO;
using System.Text.Json.Nodes;
using Grasshopper.Kernel;
using Grasshopper.Kernel.Special;
using Grasshopper.Kernel.Parameters;
using Grasshopper.Kernel.Types;
var root="/Users/r2d2/Desktop/le-boat";var meta=JsonNode.Parse(File.ReadAllText(root+"/studies/love-park/wind-study/active-document.json"));
var doc=Grasshopper.Instances.DocumentServer.ToArray().Single(d=>d.DocumentID==Guid.Parse(meta["id"].GetValue<string>()));
var action=JsonNode.Parse(File.ReadAllText(root+"/studies/love-park/wind-study/action.json"));string op=action["op"].GetValue<string>();
var solve=doc.Objects.OfType<GH_Component>().Single(c=>c.Name=="Hawa Solve");var toggle=(GH_BooleanToggle)doc.Objects.Single(o=>o.InstanceGuid==Guid.Parse(meta["run_toggle"].GetValue<string>()));
if(op=="start") {
 if(toggle.Value)throw new Exception("Set Run false before starting or extending.");
 var p=(Param_Integer)solve.Params.Input[2];p.PersistentData.Clear();p.PersistentData.Append(new GH_Integer(action["target"].GetValue<int>()));p.ExpireSolution(false);
 toggle.Value=true;toggle.ExpireSolution(false);doc.NewSolution(false);
}
if(op=="pause") {toggle.Value=false;toggle.ExpireSolution(false);doc.NewSolution(false);}
if(op=="export") {
 string state=solve.Params.Output[1].VolatileData.AllData(true).First().ToString();if(state!="completed"&&state!="paused")throw new Exception("Wait for completed or paused state.");
 var c=doc.Objects.OfType<GH_Component>().Single(c=>c.Name=="Hawa Checkpoint");var p=(Param_Boolean)c.Params.Input[3];p.PersistentData.Clear();p.PersistentData.Append(new GH_Boolean(true));p.ExpireSolution(false);doc.NewSolution(false);
}
var errors=new List<string>();foreach(var c in doc.Objects.OfType<GH_Component>())foreach(var m in c.RuntimeMessages(GH_RuntimeMessageLevel.Error))errors.Add(c.Name+": "+m);
var result=new JsonObject{["op"]=op,["name"]=meta["name"].DeepClone(),["errors"]=new JsonArray(errors.Select(e=>JsonValue.Create(e)).ToArray())};
foreach(var p in solve.Params.Output.Skip(1))result[p.Name]=string.Join(";",p.VolatileData.AllData(true).Select(v=>v.ToString()));
if(op=="inspect"||op=="save") {
 string folder=root+"/studies/love-park/wind-study/runs/"+meta["name"].GetValue<string>();
 var goo=solve.Params.Output[0].VolatileData.AllData(true).FirstOrDefault();if(goo!=null)File.WriteAllText(folder+"/solution.json",goo.GetType().GetProperty("Data").GetValue(goo).ToString());
 File.WriteAllText(folder+"/status.json",result.ToJsonString(new System.Text.Json.JsonSerializerOptions{WriteIndented=true}));
}
if(op=="save") {
 if(toggle.Value)throw new Exception("Pause before saving.");
 var c=doc.Objects.OfType<GH_Component>().Single(c=>c.Name=="Hawa Checkpoint");var p=(Param_Boolean)c.Params.Input[3];p.PersistentData.Clear();p.PersistentData.Append(new GH_Boolean(false));p.ExpireSolution(false);doc.NewSolution(false);
 if(!new GH_DocumentIO{Document=doc}.SaveQuiet(doc.FilePath))throw new Exception("Save failed");
}
if(op=="close") {
 if(toggle.Value)throw new Exception("Pause before closing.");
 Grasshopper.Instances.ActiveCanvas.Document=null;Grasshopper.Instances.DocumentServer.RemoveDocument(doc);doc.Dispose();
}
Console.WriteLine(result.ToJsonString());
