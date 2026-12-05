// SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
// Read only the copied example owned by this study. Run through Rhino MCP.
using Grasshopper.Kernel;
using System.IO;
using System.Text.Json.Nodes;
var folder="/Users/r2d2/Desktop/le-boat/studies/love-park/wind-study/transfer-v1";
var id=Guid.Parse(File.ReadAllText(folder+"/document-id.txt"));
var doc=Grasshopper.Instances.DocumentServer.ToArray().Single(d=>d.DocumentID==id);
var nodes=new JsonArray();
foreach(var c in doc.Objects.OfType<GH_Component>()) {
 var outputs=new JsonObject();
 if(new[]{"Hawa Record","Hawa Boundary Capture","Hawa Boundary Data","Hawa Solve","Hawa Result Quality"}.Contains(c.Name))
 foreach(var p in c.Params.Output) {
  var data=new JsonArray(p.VolatileData.AllData(true).Select(v=>JsonValue.Create(v.ToString())).ToArray());outputs[p.Name]=data;
 }
 var errors=new JsonArray(c.RuntimeMessages(GH_RuntimeMessageLevel.Error).Select(v=>JsonValue.Create(v)).ToArray());
 var counts=new JsonArray(c.Params.Output.Select(p=>(JsonNode)new JsonObject{["name"]=p.Name,["items"]=p.VolatileDataCount}).ToArray());
 nodes.Add(new JsonObject{["id"]=c.InstanceGuid.ToString(),["name"]=c.Name,["message"]=c.Message,["errors"]=errors,["outputs"]=outputs,["output_counts"]=counts});
}
var report=new JsonObject{["document_id"]=id.ToString(),["nodes"]=nodes};
File.WriteAllText(folder+"/live-status.json",report.ToJsonString(new System.Text.Json.JsonSerializerOptions{WriteIndented=true}));
foreach(var n in nodes.Where(n=>n["outputs"].AsObject().Count>0||n["errors"].AsArray().Count>0))Console.WriteLine(n.ToJsonString());
