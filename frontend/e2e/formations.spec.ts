import {test,expect} from "@playwright/test";
import {formationGeometry,groundGeometry} from "../src/formationGeometry";
import {scenarioSchema} from "../src/types";

test("formations are closed coherent volumes with independent surfaces and ground materials",async({request})=>{
 const s=scenarioSchema.parse(await (await request.get("/api/v1/scenarios/generated?seed=42")).json());
 for(const cut of [false,true])for(let layer=0;layer<3;layer++){
  const g=formationGeometry(s,layer,cut),index=g.getIndex()!,positions=g.getAttribute("position");
  const edges=new Map<string,number>();
  for(let i=0;i<index.count;i+=3){
    const t=[index.getX(i),index.getX(i+1),index.getX(i+2)];
    for(let j=0;j<3;j++){const a=t[j],b=t[(j+1)%3],key=a<b?a+","+b:b+","+a;edges.set(key,(edges.get(key)??0)+1)}
  }
  expect([...edges.values()].every(n=>n===2)).toBe(true);
  const count=positions.count/2,thickness=Array.from({length:count},(_,i)=>positions.getY(i)-positions.getY(i+count));
  expect(Math.min(...thickness)).toBeGreaterThan(170);
  expect(Math.max(...thickness)-Math.min(...thickness)).toBeGreaterThan(150);
  g.dispose();
 }
 const ground=groundGeometry(s),colors=ground.getAttribute("color");
 const types=new Set<string>();
 for(let i=0;i<colors.count;i++){
  const r=colors.getX(i),g=colors.getY(i),b=colors.getZ(i);
  types.add(g>r?"grass":b/r>.25?"sand":"dirt");
 }
 expect(types.size).toBe(3);
 ground.dispose();
});

test("solid geology visible through orbit with separate cutaway and full surface placement",async({page})=>{
 const errors:string[]=[];page.on("pageerror",e=>errors.push(e.message));
 await page.route("**/api/v1/scenarios/generated",async r=>{const response=await r.fetch({url:r.request().url()+"?seed=42"});await r.fulfill({response})});
 await page.goto("/");
 await expect(page.getByRole("button",{name:"Cutaway off"})).toBeVisible();
 await expect(page.locator("canvas")).toBeVisible();
 await page.screenshot({path:"../docs/solid-formations.png",fullPage:true});
 const rect=(await page.locator("canvas").boundingBox())!;
 for(let i=0;i<3;i++){
  await page.mouse.move(rect.x+rect.width*.5,rect.y+rect.height*.5);
  await page.mouse.down();await page.mouse.move(rect.x+rect.width*.75,rect.y+rect.height*.5,{steps:12});await page.mouse.up();
  await page.waitForTimeout(200);
  await page.screenshot({path:"../docs/formation-angle-"+i+".png",fullPage:true});
 }
 await page.getByRole("button",{name:"Home view"}).click();
 await page.getByRole("button",{name:"Cutaway off"}).click();
 await expect(page.getByRole("button",{name:"Cutaway on"})).toBeVisible();
 await page.screenshot({path:"../docs/formation-cutaway.png",fullPage:true});
 await page.getByRole("button",{name:"Place rig in scene"}).click();
 await expect(page.getByRole("button",{name:"Cancel placement"})).toBeVisible();
 await page.getByRole("button",{name:"Cancel placement"}).click();
 await page.getByRole("button",{name:"Heatmap off"}).click();
 await expect(page.getByRole("button",{name:"Cutaway on"})).toBeDisabled();
 expect(errors).toEqual([]);
});
