// Optional Node check of the trusted dashboard handlers against a local fixture server.
const assert = require("node:assert/strict");
const vm = require("node:vm");
const origin = process.argv[2];
assert.match(origin, /^http:\/\/127\.0\.0\.1:\d+$/);

async function main() {
  const html = await (await fetch(origin + "/")).text();
  const elements = Object.fromEntries(Array.from(html.matchAll(/ id="([^"]+)"/g),
    m => [m[1], {value:"", textContent:"", checked:false}]));
  const el = id => elements[id];
  el("budget").value="2";
  el("profile").value="default";
  el("mode").textContent="Fixture";
  const handlers = {};
  const document = {getElementById: el, querySelectorAll: () => [],
   createElement:tag=>({tag,textContent:""})};
  el("passage").append=(...children)=>{el("passage").children=children};
  const window = {addEventListener: (event, fn) => {handlers[event]=fn}};
  let last, payload;
  const request = async (path, options) => {
    assert.ok(["/ask","/tool-report"].includes(path));
    payload = JSON.parse(options.body);
    const response = await fetch(origin + path, options);
    last = await response.json();
    return {ok: response.ok, json: async () => last};
  };
  const script = html.split("<script>")[1].split("</script>")[0];
  vm.runInNewContext(script, {document, window, TextDecoder, fetch:request});
  async function ask(text) {
    last=null;
    el("q").value=text;
    await el("send").onclick();
    assert.ok(last?.route, el("answer").textContent);
    assert.notEqual(el("route").textContent,"Stopped",el("answer").textContent);
    return last;
  }
  el("follow").checked=true;
  await ask("Remember a lighthouse");
  assert.match(el("turnList").textContent,/lighthouse/);
  assert.deepEqual((await ask("Describe it")).context_positions,[0]);
  assert.equal((await ask("4 * 5")).answer,"20");
  assert.match(el("turnCount").textContent,/^2 of 8/);
  el("notes").value="Private appointment at noon";
  assert.equal((await ask("appointment")).calls,0);
  assert.deepEqual(payload.turns,[]);
  await el("summarizeNotes").onclick();
  assert.equal(last.route,"Note highlights");
  assert.equal(last.calls,0);
  assert.match(el("answer").textContent,/Line 1/);
  el("notes").value="";
  await ask("One more thing");
  assert.doesNotMatch(JSON.stringify(payload.turns),/appointment/);
  el("profile").value="second";
  el("profile").oninput();
  assert.equal(el("follow").checked,false);
  assert.equal(el("turnList").textContent,"");
  await ask("Clean slate");
  assert.deepEqual(payload.turns,[]);
  el("follow").checked=true;
  for(let i=0;i<9;i++)await ask("Topic number "+i);
  assert.match(el("turnCount").textContent,/^8 of 8/);
  assert.doesNotMatch(el("turnList").textContent,/Topic number 0/);
  el("forgetTurns").onclick();
  assert.equal(el("turnList").textContent,"");
  el("csvDemo").onclick();
  assert.equal((await ask(el("q").value)).calls,0);
  assert.match(el("answer").textContent,/28000/);
  el("reset").onclick();
  el("follow").checked=true;
  const pending=ask("Never retain after switching profiles");
  el("profile").oninput();
  await pending;
  assert.equal(el("turnList").textContent,"");
  el("reason").value="math";
  assert.equal((await ask("6 packs with 8 items each")).answer,"48");
  assert.match(el("breakdown").textContent,/s0 = n0 × n1 = 48/);
  assert.equal(el("turnList").textContent,"");
  el("fieldsDemo").onclick();
  const record=await ask(el("q").value);
  assert.equal(record.fields.ticket,"007");
  assert.equal(record.calls,0);
  assert.match(el("breakdown").textContent,/departure · Line 4/);
  el("notes").value="🕰 The counter is not open after 5.";
  el("share").checked=true;
  const quote=await ask("Is the counter open?");
  assert.equal(quote.citation.quote,"open");
  assert.equal(el("citation").open,true);
  assert.equal(el("passage").children[0],"🕰 The counter is not ");
  assert.equal(el("passage").children[1].tag,"mark");
  assert.equal(el("passage").children[1].textContent,"open");
  el("reset").onclick();
  assert.equal(el("citation").hidden,true);
  el("docFile").files=[{name:"confidential.md",size:80,
    arrayBuffer:async()=>new TextEncoder().encode("City: ಬೆಂಗಳೂರು").buffer}];
  el("compare").checked=true;el("share").checked=true;el("wiki").checked=true;
  const docResult=await ask("fields: city");
  assert.equal(docResult.fields.city,"ಬೆಂಗಳೂರು");
  assert.equal(docResult.calls,0);
  assert.deepEqual(Object.keys(payload).sort(),["document","question"]);
  el("docFile").files=[];
  el("removeDoc").onclick();
  const [manifest, journal]=JSON.parse(require("node:fs").readFileSync(0,"utf8"));
  el("pairFiles").files=[{name:"a.json",size:manifest.length,text:async()=>manifest},
                        {name:"a.jsonl",size:journal.length,text:async()=>journal}];
  await el("pairFiles").onchange();
  assert.match(el("pairStats").textContent,/SIMULATION/);
  assert.match(el("pairStats").textContent,/Recorded · 12 calls · 36 tokens/);
  assert.match(el("pairStats").textContent,/Projected tool-first · 4 calls · 12 tokens/);
  el("pairFiles").files[1].text=async()=>journal+" ";
  await el("pairFiles").onchange();
  assert.match(el("pairStats").textContent,/Cannot verify/);
  handlers.pagehide();
  assert.equal(el("follow").checked,false);
  console.log("Dashboard HTTP and JavaScript checks passed");
}
main().catch(error => {console.error(error);process.exitCode=1});
