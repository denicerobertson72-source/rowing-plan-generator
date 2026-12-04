import { test, expect, Page, Route, TestInfo } from "@playwright/test";

async function traceGeneration(page:Page, trigger:()=>Promise<void>, label:string, testInfo:TestInfo) {
  const started=Date.now(), responseObservationLimitMs=30_000;
  let requestAt:number|undefined, responseAt:number|undefined, requestFailureAt:number|undefined, phase="registering_observers", observedRequest:any, observedResponse:any, observerError:string|undefined;
  const consoleErrors:string[]=[];
  const onConsole=(message:any)=>{if(message.type()==="error")consoleErrors.push(message.text().slice(0,300));};
  const onPageError=(error:Error)=>consoleErrors.push(error.message.slice(0,300));
  const isGeneration=(value:any)=>value.request ? value.request().method()==="POST"&&/\/athletes\/[^/]+\/plans\/generate$/.test(new URL(value.url()).pathname) : value.method()==="POST"&&/\/athletes\/[^/]+\/plans\/generate$/.test(new URL(value.url()).pathname);
  const onRequest=(value:any)=>{if(isGeneration(value)){requestAt??=Date.now();observedRequest=value;}};
  const onResponse=(value:any)=>{if(isGeneration(value)){responseAt??=Date.now();observedResponse=value;}};
  const onRequestFailed=(value:any)=>{if(isGeneration(value)){requestFailureAt??=Date.now();observedRequest=value;}};
  page.on("console",onConsole); page.on("pageerror",onPageError); page.on("request",onRequest); page.on("response",onResponse); page.on("requestfailed",onRequestFailed);
  const request=page.waitForRequest(isGeneration,{timeout:5000}).then(value=>{requestAt??=Date.now();observedRequest=value;return value;}).catch(()=>null);
  const response=page.waitForResponse(isGeneration,{timeout:responseObservationLimitMs}).then(value=>{responseAt??=Date.now();observedResponse=value;return value;}).catch(()=>null);
  let sent:any=null, received:any=null;
  try {
    phase="triggering_generation"; await trigger();
    phase="observing_generation_response"; [sent,received]=await Promise.all([request,response]);
    phase="response_observation_complete";
  } catch (error) {
    observerError=error instanceof Error ? error.message : String(error);
    phase=/Test timeout/i.test(observerError) ? "test_timeout_interrupted_observation" : "generation_observation_error";
    throw error;
  } finally {
    const activeRequest=sent??observedRequest;
    const activeResponse=received??observedResponse;
    const failure=activeRequest?.failure?.();
    const result:Record<string,unknown>={label,phase,request_sent:Boolean(activeRequest),request_ms:requestAt?requestAt-started:null,response_received:Boolean(activeResponse),response_ms:responseAt?responseAt-started:null,response_observation_limit_ms:responseObservationLimitMs,response_observation_elapsed_ms:Date.now()-started,request_failed:Boolean(requestFailureAt),request_failure_ms:requestFailureAt?requestFailureAt-started:null,request_failure_error:failure?.errorText??null,test_timeout_limit_ms:testInfo.timeout,test_timeout_interrupted_observation:phase==="test_timeout_interrupted_observation",observer_error:observerError??null,duration_ms:Date.now()-started,console_errors:consoleErrors};
    if(activeResponse){const body=await activeResponse.text(); let json:any={};try{json=JSON.parse(body)}catch{}; const plan=json.plan;
      Object.assign(result,{status:activeResponse.status(),error_code:json.detail?.error_code??null,error_id:json.detail?.error_id??null,reason:json.detail?.planning_conflicts?.[0]??json.detail?.constraint_errors?.[0]??null,plan_id:json.plan_id??null,plan_start:Array.isArray(plan?.sessions)&&plan.sessions.length?plan.sessions.map((item:any)=>item.date).sort()[0]:null,plan_end:Array.isArray(plan?.sessions)&&plan.sessions.length?plan.sessions.map((item:any)=>item.date).sort().at(-1):null});}
    await testInfo.attach("generation-trace.json",{body:JSON.stringify(result,null,2),contentType:"application/json"});
    page.off("console",onConsole);page.off("pageerror",onPageError);page.off("request",onRequest);page.off("response",onResponse);page.off("requestfailed",onRequestFailed);
  }
  return {label,request_sent:Boolean(sent),status:received?.status(),response_received:Boolean(received)};
}

const developerDiagnostic={
  planning_date:"2026-11-18",planning_end:"2026-12-25",
  r2:{recommended_physical_minutes:2714},
  r3:{rowing_specific_minutes:2084,strength_minutes:630,general_aerobic_minutes:0},
  r4_status:{success:true,infeasibilities:[]},conservation:{r2:2714,r3:2714,r4:2714,r5:2714,pass:true},
  structural_validation:"PASS",training_plausibility:"GOOD",r6_results:[],
  baseline_and_tolerance_evidence:{baseline:{version:"r9f5b1-baseline-tolerance-evidence-v1",reported_observations:[{metric:"strength_minutes",value:null,known:false}]},tolerance:{private_readiness_used:false},prospective_comparison:{status:"descriptive_prospective_comparison_not_progression_gate"}},
  diagnostic_timing_ms:{baseline_and_tolerance_evidence:0.3},
  calendar:[{date:"2026-11-18",components:[]}],workouts:[],future_diagnostic_field:{preserved:true},
};

async function developerRoutes(page:Page,{authorized=true,delay=false}:{authorized?:boolean,delay?:boolean}={}) {
  await page.route("**/api/v1/account/developer-diagnostics-access",(route:Route)=>route.fulfill({contentType:"application/json",body:JSON.stringify({developer_diagnostics_authorized:authorized})}));
  await page.route("**/api/v1/account/athlete",(route:Route)=>route.fulfill({contentType:"application/json",body:JSON.stringify({athlete_id:"developer-athlete",plan_id:"developer-plan",athlete_profile:{}})}));
  let runs=0;
  await page.route("**/api/v1/athletes/developer-athlete/diagnostics/v3-persisted",async (route:Route)=>{runs++;if(delay)await new Promise(resolve=>setTimeout(resolve,250));await route.fulfill({contentType:"application/json",headers:{"Cache-Control":"no-store"},body:JSON.stringify(developerDiagnostic)});});
  return()=>runs;
}

test("Account login uses password-manager fields without app password storage", async ({page}) => {
  await page.goto("/account");
  const email=page.getByLabel("Email"), password=page.getByLabel("Password");
  await expect(email).toHaveAttribute("autocomplete","username");
  await expect(password).toHaveAttribute("autocomplete","current-password");
  await password.fill("never-store-this-password");
  expect(await page.evaluate(() => Object.keys(localStorage).every(key => !localStorage.getItem(key)?.includes("never-store-this-password")))).toBeTruthy();
  expect(await page.evaluate(() => Object.keys(sessionStorage).every(key => !sessionStorage.getItem(key)?.includes("never-store-this-password")))).toBeTruthy();
});

test("Developer Diagnostics is explicitly authorized, read-only, and preserves the approved response", async ({page,context}) => {
  await context.grantPermissions(["clipboard-read","clipboard-write"]);
  const runs=await developerRoutes(page,{delay:true});
  let writes=0,planGeneration=0;
  page.on("request",request=>{if(["POST","PUT","PATCH","DELETE"].includes(request.method()))writes++;if(request.url().includes("/plans/generate"))planGeneration++;});
  await page.goto("/developer-diagnostics");
  await expect(page.getByRole("link",{name:"Developer diagnostics"})).toBeVisible();
  await expect(page.getByText("Developer access authorized for the selected athlete.")).toBeVisible();
  expect(runs()).toBe(0);
  await page.getByLabel("Snapshot label (optional)").fill("Winter review / 2026");
  await page.getByRole("button",{name:"Run persisted V3 diagnostic"}).dblclick();
  await expect(page.getByText("200 OK · read-only diagnostic captured")).toBeVisible();
  expect(runs()).toBe(1);
  expect(writes).toBe(0);expect(planGeneration).toBe(0);
  await expect(page.getByText("2714").first()).toBeVisible();
  await page.locator(".diagnostic-section",{hasText:"Training baseline and tolerance evidence"}).locator("summary").click();
  await expect(page.getByText("r9f5b1-baseline-tolerance-evidence-v1").first()).toBeVisible();
  await page.locator(".diagnostic-section",{hasText:"Additional response fields"}).locator("summary").click();
  await expect(page.getByText("future_diagnostic_field")).toBeVisible();
  await page.getByRole("button",{name:"Clear all"}).click();
  await page.locator(".diagnostic-section",{hasText:"Training baseline and tolerance evidence"}).getByRole("checkbox").check();
  await page.getByRole("button",{name:"Copy selected summary"}).click();
  const selectedClipboard=await page.evaluate(()=>navigator.clipboard.readText());
  expect(selectedClipboard).toContain("Training baseline and tolerance evidence");
  expect(selectedClipboard).not.toContain('"calendar"');
  const download=page.waitForEvent("download");
  await page.getByRole("button",{name:"Download full JSON"}).click();
  const downloaded=await download;
  expect(downloaded.suggestedFilename()).toMatch(/^winter-review-2026-.*\.json$/);
  const stream=await downloaded.createReadStream();let downloadedJson="";
  for await (const chunk of stream!) downloadedJson+=chunk.toString();
  expect(downloadedJson).toContain('"diagnostic"');
  expect(downloadedJson).toContain("future_diagnostic_field");
  await page.getByRole("button",{name:"Copy full JSON"}).click();
  const clipboard=await page.evaluate(()=>navigator.clipboard.readText());
  expect(clipboard).toContain("future_diagnostic_field");
  expect(clipboard).not.toContain("access_token");
  expect(clipboard).toContain('"private_readiness_used": false');
});

test("Developer Diagnostics denies direct page use when server access status is false", async ({page}) => {
  const runs=await developerRoutes(page,{authorized:false});
  await page.goto("/developer-diagnostics");
  await expect(page.getByText("Developer Diagnostics is not enabled for this account.")).toBeVisible();
  await expect(page.getByRole("button",{name:"Run persisted V3 diagnostic"})).toBeDisabled();
  expect(runs()).toBe(0);
});

test("Developer Diagnostics clears stale output and gives an actionable unrecoverable-auth message", async ({page}) => {
  await developerRoutes(page);
  await page.route("**/api/v1/athletes/developer-athlete/diagnostics/v3-persisted",route=>route.fulfill({status:401,contentType:"application/json",body:JSON.stringify({detail:"expired"})}));
  await page.goto("/developer-diagnostics");
  await page.getByRole("button",{name:"Run persisted V3 diagnostic"}).click();
  await expect(page.getByRole("alert").filter({hasText:"session has expired"})).toBeVisible();
  await expect(page.getByText("2714")).toHaveCount(0);
});

test("Developer Diagnostics retries its read-only request once after a mocked Supabase refresh", async ({page}) => {
  test.skip(!process.env.NEXT_PUBLIC_SUPABASE_URL,"requires the isolated mocked-Supabase browser runner");
  const expiresAt=Math.floor(Date.now()/1000)+3600;
  await page.addInitScript(({expiresAt})=>{
    localStorage.setItem("sb-diagnostic-auth-auth-token",JSON.stringify({
      access_token:"stale-access-token",refresh_token:"test-refresh-token",expires_at:expiresAt,
      user:{id:"developer-user",aud:"authenticated",role:"authenticated",email:"developer@example.invalid"},
    }));
  },{expiresAt});
  let refreshes=0;const diagnosticAuthorizations:string[]=[];
  await page.route("**/auth/v1/token**",async(route:Route)=>{
    refreshes++;
    await route.fulfill({contentType:"application/json",body:JSON.stringify({
      access_token:"fresh-access-token",refresh_token:"rotated-refresh-token",expires_in:3600,expires_at:expiresAt,
      token_type:"bearer",user:{id:"developer-user",aud:"authenticated",role:"authenticated",email:"developer@example.invalid"},
    })});
  });
  await page.route("**/api/v1/account/developer-diagnostics-access",route=>route.fulfill({contentType:"application/json",body:JSON.stringify({developer_diagnostics_authorized:true})}));
  await page.route("**/api/v1/account/athlete",route=>route.fulfill({contentType:"application/json",body:JSON.stringify({athlete_id:"developer-athlete",plan_id:"developer-plan",athlete_profile:{}})}));
  await page.route("**/api/v1/athletes/developer-athlete/diagnostics/v3-persisted",async(route:Route)=>{
    diagnosticAuthorizations.push(route.request().headers().authorization||"");
    if(diagnosticAuthorizations.length===1){await route.fulfill({status:401,contentType:"application/json",body:JSON.stringify({detail:"expired"})});return;}
    await route.fulfill({contentType:"application/json",headers:{"Cache-Control":"no-store"},body:JSON.stringify(developerDiagnostic)});
  });
  await page.goto("/developer-diagnostics");
  await page.getByRole("button",{name:"Run persisted V3 diagnostic"}).click();
  await expect(page.getByText("200 OK · read-only diagnostic captured")).toBeVisible();
  expect(diagnosticAuthorizations).toEqual(["Bearer stale-access-token","Bearer fresh-access-token"]);
  expect(refreshes).toBe(1);
  expect((await page.content())).not.toContain("fresh-access-token");
  expect((await page.content())).not.toContain("test-refresh-token");
});

test("Developer Diagnostics does not refresh a forbidden response", async ({page}) => {
  test.skip(!process.env.NEXT_PUBLIC_SUPABASE_URL,"requires the isolated mocked-Supabase browser runner");
  const expiresAt=Math.floor(Date.now()/1000)+3600;
  await page.addInitScript(({expiresAt})=>localStorage.setItem("sb-diagnostic-auth-auth-token",JSON.stringify({
    access_token:"valid-access-token",refresh_token:"test-refresh-token",expires_at:expiresAt,
    user:{id:"developer-user",aud:"authenticated",role:"authenticated",email:"developer@example.invalid"},
  })),{expiresAt});
  let refreshes=0,requests=0;
  await page.route("**/auth/v1/token**",route=>{refreshes++;return route.abort();});
  await page.route("**/api/v1/account/developer-diagnostics-access",route=>route.fulfill({contentType:"application/json",body:JSON.stringify({developer_diagnostics_authorized:true})}));
  await page.route("**/api/v1/account/athlete",route=>route.fulfill({contentType:"application/json",body:JSON.stringify({athlete_id:"developer-athlete",plan_id:"developer-plan",athlete_profile:{}})}));
  await page.route("**/api/v1/athletes/developer-athlete/diagnostics/v3-persisted",route=>{requests++;return route.fulfill({status:403,contentType:"application/json",body:JSON.stringify({detail:"forbidden"})});});
  await page.goto("/developer-diagnostics");
  await page.getByRole("button",{name:"Run persisted V3 diagnostic"}).click();
  await expect(page.getByRole("alert").filter({hasText:"cannot make that change"})).toBeVisible();
  expect(requests).toBe(1);expect(refreshes).toBe(0);
});

test("Developer Diagnostics discards an in-flight response after the selected athlete changes", async ({page}) => {
  let accountReads=0;
  await page.route("**/api/v1/account/developer-diagnostics-access",route=>route.fulfill({contentType:"application/json",body:JSON.stringify({developer_diagnostics_authorized:true})}));
  await page.route("**/api/v1/account/athlete",route=>{
    accountReads++;
    return route.fulfill({contentType:"application/json",body:JSON.stringify({athlete_id:accountReads===1?"developer-athlete":"different-athlete",plan_id:"developer-plan",athlete_profile:{}})});
  });
  await page.route("**/api/v1/athletes/developer-athlete/diagnostics/v3-persisted",async(route:Route)=>{
    await new Promise(resolve=>setTimeout(resolve,200));
    await route.fulfill({contentType:"application/json",body:JSON.stringify(developerDiagnostic)});
  });
  await page.goto("/developer-diagnostics");
  await page.getByRole("button",{name:"Run persisted V3 diagnostic"}).click();
  await page.evaluate(()=>window.dispatchEvent(new Event("focus")));
  await expect.poll(()=>accountReads).toBeGreaterThan(1);
  await page.waitForTimeout(250);
  await expect(page.getByText("2714")).toHaveCount(0);
});

test("Profile accepts an empty preferred long-session day through save and generation", async ({page},testInfo) => {
  testInfo.setTimeout(40_000);
  await page.goto("/profile"); await expect(page.getByText("Synthetic Step 6B Rower")).toBeVisible();
  const days=page.locator('input[name^="preferred-long-"]');
  for (let index=0;index<await days.count();index++) if (await days.nth(index).isChecked()) await days.nth(index).uncheck();
  let savedPreference:unknown;
  page.on("request",request=>{if(request.method()==="PUT"&&request.url().includes("/athletes/")) savedPreference=JSON.parse(request.postData()||"{}").athlete_profile?.preferences?.preferred_long_session_days;});
  await page.getByRole("button",{name:"Save scheduling preferences"}).click();
  await expect(page.getByRole("status")).toContainText("Scheduling preferences saved");
  expect(savedPreference).toEqual([]);
  // The success toast is set before React's finally block releases `saving`.
  // Wait for the actual generation control rather than racing that state edge.
  await expect(page.getByRole("button",{name:"Update plan with these choices"})).toBeEnabled();
  const generation=await traceGeneration(page,()=>page.getByRole("button",{name:"Update plan with these choices"}).click(),"empty-preferred-long-day",testInfo);
  expect(generation.request_sent,"generation request was not initiated").toBeTruthy();
  expect(generation.status,"generation response was not successful").toBe(200);
  await expect(page.getByRole("status")).toContainText("Plan updated");
  expect(await days.evaluateAll(items=>items.every(item=>!(item as HTMLInputElement).checked))).toBeTruthy();
});

test("Profile assessment history appends and edits one measurement without replacing prior evidence", async ({page}) => {
  await page.goto("/profile");
  const writes:any[]=[]; let generationRequests=0;
  page.on("request", request => {
    if (request.method()==="PUT" && request.url().includes("/athletes/")) writes.push(JSON.parse(request.postData()||"{}"));
    if (request.method()==="POST" && request.url().includes("/plans/generate")) generationRequests++;
  });

  await page.getByRole("button", {name:"New testing episode"}).click();
  await page.getByLabel("Episode name").fill("Winter 2026 battery");
  await page.getByLabel("Assessment protocol").selectOption("thirty_min_rate_capped_optional");
  await page.getByLabel("Assessment measurement type").selectOption("average_watts");
  await page.getByLabel("Assessment result").fill("165");
  await page.getByLabel("Assessment date").fill("2026-11-20");
  await page.getByRole("button", {name:"Add result"}).click();
  await expect(page.getByText(/30-minute R20: 165 W/i)).toBeVisible();

  await page.getByRole("button", {name:"Add assessment result"}).click();
  await page.getByLabel("Assessment protocol").selectOption("seven_stroke_peak");
  await page.getByLabel("Assessment result").fill("287");
  await page.getByLabel("Assessment date").fill("2026-11-23");
  await page.getByRole("button", {name:"Add result"}).click();
  await expect(page.getByText(/Seven-stroke peak power: 287 W/i)).toBeVisible();

  const firstPayload=writes[0].athlete_profile;
  const firstBlock=firstPayload.tests.testing_blocks.at(-1);
  const firstMeasurement=firstBlock.performance_tests.find((item:any)=>item.protocol==="thirty_min_rate_capped_optional");
  const secondPayload=writes[1].athlete_profile;
  const secondBlock=secondPayload.tests.testing_blocks.at(-1);
  const sevenMeasurement=secondBlock.performance_tests.find((item:any)=>item.protocol==="seven_stroke_peak");
  expect(secondBlock.performance_tests).toHaveLength(2);
  expect(secondBlock.performance_tests.find((item:any)=>item.protocol==="thirty_min_rate_capped_optional").id).toBe(firstMeasurement.id);
  expect(secondBlock.performance_tests.find((item:any)=>item.protocol==="seven_stroke_peak").id).toBe(sevenMeasurement.id);
  expect(secondBlock.performance_tests.find((item:any)=>item.protocol==="seven_stroke_peak").peak_watts).toBe(287);

  await page.getByRole("button", {name:/Edit 30-minute R20 result/i}).click();
  await page.getByLabel("Assessment measurement type").selectOption("distance_meters");
  await page.getByLabel("Assessment result").fill("170");
  await page.getByRole("button", {name:"Save assessment changes"}).click();
  const edited=writes[2].athlete_profile.tests.testing_blocks.at(-1).performance_tests;
  expect(edited).toHaveLength(2);
  expect(edited.find((item:any)=>item.protocol==="thirty_min_rate_capped_optional").id).toBe(firstMeasurement.id);
  expect(edited.find((item:any)=>item.protocol==="thirty_min_rate_capped_optional").distance_meters).toBe(170);
  expect(edited.find((item:any)=>item.protocol==="thirty_min_rate_capped_optional").average_watts).toBeUndefined();
  expect(edited.find((item:any)=>item.protocol==="seven_stroke_peak").id).toBe(sevenMeasurement.id);
  const writesBeforeCancel=writes.length;
  await page.getByRole("button", {name:/Edit 30-minute R20 result/i}).click();
  await page.getByLabel("Assessment result").fill("999");
  await page.getByRole("button", {name:"Cancel"}).last().click();
  expect(writes).toHaveLength(writesBeforeCancel);
  page.once("dialog", dialog => dialog.dismiss());
  await page.getByRole("button", {name:/Delete 30-minute R20 result/i}).click();
  expect(writes).toHaveLength(writesBeforeCancel);
  page.once("dialog", dialog => dialog.accept());
  await page.getByRole("button", {name:/Delete 30-minute R20 result/i}).click();
  await expect(page.getByText(/30-minute R20:/i)).toHaveCount(0);
  await page.reload();
  await expect(page.getByText(/30-minute R20:/i)).toHaveCount(0);
  expect(generationRequests).toBe(0);
});

test("Profile saves optional cross-training capability without scheduling it", async ({page}) => {
  await page.goto("/profile");
  await expect(page.getByText("Cross-training options")).toBeVisible();
  await page.getByRole("checkbox", {name:"Bike / bike erg"}).check();
  await page.locator('select[name="cross-training-bike-familiarity"]').selectOption("regular");
  await page.locator('select[name="cross-training-bike-preference"]').selectOption("prefer");
  let saved:any;
  page.on("request",request=>{if(request.method()==="PUT"&&request.url().includes("/athletes/"))saved=JSON.parse(request.postData()||"{}");});
  await page.getByRole("button",{name:"Save profile details"}).click();
  await expect.poll(()=>saved?.athlete_profile?.cross_training?.modalities?.bike).toEqual({enabled:true,familiarity:"regular",preference:"prefer",routine_standalone_authorized:false,supplemental_aerobic_authorized:false,weather_substitution_authorized:false});
});

test("ordinary Profile edits preserve persisted dated-constraint fields without generating a plan", async ({page}) => {
  await page.addInitScript(()=>localStorage.removeItem("rowing-plan-session-v1"));
  const accountResponse=page.waitForResponse(response=>response.request().method()==="GET"&&new URL(response.url()).pathname.endsWith("/api/v1/account/athlete"));
  await page.goto("/profile");
  const account=await (await accountResponse).json();
  expect(typeof account.athlete_id).toBe("string");
  expect(account.athlete_profile).toMatchObject({dated_training_constraints:[{max_training_minutes:0,category_permissions:{strength:false},modality_permissions:{on_water:false}}],training_preferences:{category_opt_outs:["general_aerobic"]},training_context:{demanding_double_authorized:false},cross_training:{modalities:{bike:{routine_standalone_authorized:false,supplemental_aerobic_authorized:false,weather_substitution_authorized:false}}}});
  expect(account.athlete_profile.weekly_availability.find((item:any)=>item.weekday==="monday").category_permissions).toEqual({strength:false});
  let generationRequests=0;
  page.on("request",request=>{if(request.method()==="POST"&&request.url().includes("/plans/generate"))generationRequests++;});
  await page.getByRole("textbox",{name:"Name",exact:true}).fill("Synthetic Step 6B Rower preserved");
  const saved=page.waitForResponse(response=>response.request().method()==="PUT"&&/\/api\/v1\/athletes\/[^/]+$/.test(new URL(response.url()).pathname));
  await page.getByRole("button",{name:"Save profile details"}).click();
  const savedResponse=await saved;
  expect(new URL(savedResponse.url()).pathname.endsWith(`/athletes/${account.athlete_id}`),"Profile save used the authenticated selected athlete identity").toBeTruthy();
  const payload=await savedResponse.json();
  expect(payload.athlete_profile.dated_training_constraints).toEqual([{date:"2026-09-16",available:true,max_training_minutes:0,category_permissions:{strength:false},modality_permissions:{on_water:false}}]);
  expect(payload.athlete_profile.weekly_availability.find((item:any)=>item.weekday==="monday").category_permissions).toEqual({strength:false});
  expect(payload.athlete_profile.training_preferences.category_opt_outs).toEqual(["general_aerobic"]);
  expect(payload.athlete_profile.training_context.demanding_double_authorized).toBe(false);
  expect(payload.athlete_profile.cross_training.modalities.bike).toMatchObject({routine_standalone_authorized:false,supplemental_aerobic_authorized:false,weather_substitution_authorized:false});
  const reloaded=page.waitForResponse(response=>response.request().method()==="GET"&&new URL(response.url()).pathname.endsWith("/api/v1/account/athlete"));
  await page.reload();
  const persisted=await (await reloaded).json();
  expect(persisted.athlete_id).toBe(account.athlete_id);
  expect(persisted.plan_id).toBe(account.plan_id);
  expect(persisted.athlete_profile).toMatchObject({dated_training_constraints:[{max_training_minutes:0,category_permissions:{strength:false},modality_permissions:{on_water:false}}],training_preferences:{category_opt_outs:["general_aerobic"]},training_context:{demanding_double_authorized:false},cross_training:{modalities:{bike:{routine_standalone_authorized:false,supplemental_aerobic_authorized:false,weather_substitution_authorized:false}}}});
  expect(persisted.athlete_profile.weekly_availability.find((item:any)=>item.weekday==="monday").category_permissions).toEqual({strength:false});
  await expect(page.getByRole("textbox",{name:"Name",exact:true})).toHaveValue("Synthetic Step 6B Rower preserved");
  expect(generationRequests).toBe(0);
  expect(await page.evaluate(()=>JSON.parse(localStorage.getItem("rowing-plan-session-v1")||"{}").planId)).toBe(account.plan_id);
});

test("Profile maps server capacity validation errors to the field", async ({page}) => {
  await page.setViewportSize({width:390,height:844}); await page.goto("/profile");
  await page.route("**/api/v1/athletes/**",route=>route.fulfill({status:422,contentType:"application/json",body:JSON.stringify({detail:{validation_errors:["Current rowing sessions per week must be a non-negative whole number."]}})}));
  await page.getByRole("button",{name:"Save profile details"}).click();
  const field=page.getByLabel("About how many rowing/erg sessions do you currently do in a typical week?");
  await expect(field).toHaveAttribute("aria-invalid","true");
  const described=await field.getAttribute("aria-describedby"); expect(described).toBeTruthy();
  await expect(page.locator(`#${described}`)).toContainText("must be a non-negative whole number");
  expect(await field.evaluate(element=>document.activeElement===element)).toBeTruthy();
  expect(await field.evaluate(element=>{const box=element.getBoundingClientRect();return box.top>=0&&box.bottom<window.innerHeight-56;})).toBeTruthy();
  expect(await page.locator("body").evaluate(element=>element.scrollWidth<=window.innerWidth)).toBeTruthy();
});

test("Profile shows an unmapped server validation error without marking fields", async ({page}) => {
  await page.goto("/profile");
  await page.route("**/api/v1/athletes/**",route=>route.fulfill({status:422,contentType:"application/json",body:JSON.stringify({detail:{validation_errors:["Maximum heart rate must be greater than resting heart rate."]}})}));
  await page.getByRole("button",{name:"Save profile details"}).click();
  await expect(page.getByText("Maximum heart rate must be greater than resting heart rate.")).toBeVisible();
  await expect(page.locator('[aria-invalid="true"]')).toHaveCount(0);
  await expect(page.getByText("highlighted",{exact:false})).toHaveCount(0);
});

test("Profile distinguishes a generation 422 from a profile-save validation failure", async ({page}) => {
  await page.goto("/profile"); await expect(page.getByText("Synthetic Step 6B Rower")).toBeVisible();
  const before=await page.evaluate(()=>JSON.parse(localStorage.getItem("rowing-plan-session-v1")||"{}")); let profileWrites=0;
  page.on("request",request=>{if(request.method()==="PUT"&&request.url().includes("/athletes/"))profileWrites++;});
  await page.route("**/api/v1/athletes/*/plans/generate",route=>route.fulfill({status:422,contentType:"application/json",body:JSON.stringify({detail:{error_code:"planning_conflict",planning_conflicts:["Your fixed training commitments leave no feasible day for strength."]}})}));
  await page.getByRole("button",{name:"Update plan with these choices"}).click();
  const alert=page.getByRole("alert").filter({hasText:"Your profile was saved, but"});
  await expect(alert).toContainText("Your profile was saved, but we couldn't update your plan.");
  await expect(alert).toContainText("leave no feasible day for strength");
  expect(profileWrites).toBe(0);
  expect(await page.evaluate(()=>JSON.parse(localStorage.getItem("rowing-plan-session-v1")||"{}"))).toEqual(before);
});

test("Profile displays the preserved hard-constraint reason from generation", async ({page}) => {
  await page.goto("/profile");
  const failure={detail:{error_code:"hard_constraint",constraint_errors:["Rowing is prohibited on 2026-09-07."]}};
  await page.route("**/api/v1/athletes/*/plans/generate",route=>route.fulfill({status:422,contentType:"application/json",body:JSON.stringify(failure)}));
  await page.getByRole("button",{name:"Update plan with these choices"}).click();
  const alert=page.getByRole("alert").filter({hasText:"Your profile was saved, but"});
  await expect(alert).toContainText("Rowing is prohibited on 2026-09-07.");
  await expect(alert).not.toContainText("request_rejected");
});

test("Profile generation does not expose an unexpected server exception", async ({page}) => {
  await page.goto("/profile");
  await page.route("**/api/v1/athletes/*/plans/generate",route=>route.fulfill({status:500,contentType:"application/json",body:JSON.stringify({detail:{error_code:"plan_generation_failed",error_id:"pg_test123"}})}));
  await page.getByRole("button",{name:"Update plan with these choices"}).click();
  const alert=page.getByRole("alert").filter({hasText:"Your profile was saved, but the plan couldn't be updated."});
  await expect(alert).toBeVisible();
  await expect(alert).toContainText("Reference: pg_test123");
  await expect(alert).not.toContainText("not enough values to unpack");
});

test("Step 6B race draft create, failure guard, duplicate guard, and plan invalidation", async ({page}) => {
  let writes=0;
  page.on("request", request => { if (request.method()==="PUT" && request.url().includes("/athletes/")) writes++; });
  await page.goto("/profile");
  await expect(page.getByText("Synthetic Step 6B Rower")).toBeVisible();
  const initial=page.locator(".race-editor");
  await expect(initial).toHaveCount(3);
  await page.getByRole("button",{name:"Add race"}).click();
  await page.getByLabel("Race name").fill("Synthetic Oct 5");
  await page.getByLabel("Start date").fill("2026-10-05");
  await page.getByLabel("Priority").selectOption("B");
  await expect(page.getByRole("dialog")).toBeVisible();
  await expect(initial).toHaveCount(3);
  await page.getByRole("button",{name:"Save race"}).dblclick();
  await expect(page.getByRole("status")).toContainText("Race saved");
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await expect(page.locator(".race-editor")).toHaveCount(4);
  expect(writes).toBe(1);
  const text=await page.locator(".race-editor").allTextContents();
  expect(text.join(" ")).toMatch(/Sep C[\s\S]*Oct 5[\s\S]*Oct B[\s\S]*Nov A/);
  await page.getByRole("button",{name:"Edit race"}).last().click();
  await page.getByLabel("Start date").fill("2026-09-15");
  await expect(page.locator(".race-editor").last()).toContainText("Synthetic Nov A");
  await page.getByRole("button",{name:"Save race"}).click();
  await expect(page.getByRole("status")).toContainText("Race saved");
  // Races render chronologically, so verify the edited card independent of
  // its position after its date moves earlier.
  await expect(page.locator(".race-editor", {hasText:"Synthetic Nov A"})).toContainText("2026-09-15");
  await page.getByRole("button",{name:"Edit race"}).first().click();
  await page.getByLabel("Race name").fill("Failure stays local");
  await page.route("**/api/v1/athletes/**", route => route.fulfill({status:500,body:"failure"}));
  await page.getByRole("button",{name:"Save race"}).click();
  await expect(page.getByRole("alert").filter({hasText:"Couldn’t save"})).toContainText("Couldn’t save");
  await expect(page.getByRole("dialog")).toBeVisible();
  await expect(page.getByLabel("Race name")).toHaveValue("Failure stays local");
  await page.unroute("**/api/v1/athletes/**");
});

test("Week presents semantic cards without internal role labels or narrow-screen overflow", async ({page},testInfo) => {
  await page.setViewportSize({width:375,height:812});
  await page.goto("/profile");
  await expect(page.getByText("Synthetic Step 6B Rower")).toBeVisible();
  await expect(page.getByRole("button",{name:"Update plan with these choices"})).toBeEnabled();
  const generation=await traceGeneration(page,()=>page.getByRole("button",{name:"Update plan with these choices"}).click(),"semantic-cards",testInfo);
  expect(generation.request_sent,"generation request was not initiated").toBeTruthy();
  expect(generation.status,"generation response was not successful").toBe(200);
  await expect(page.getByRole("status")).toContainText("Plan updated");
  await page.goto("/week");
  await expect(page.getByRole("heading",{name:"Week"})).toBeVisible();
  await expect(page.locator(".week-card").first()).toBeVisible();
  await expect(page.getByText("AEROBIC_BASE")).toHaveCount(0);
  expect(await page.locator("body").evaluate(element=>element.scrollWidth<=window.innerWidth)).toBeTruthy();
  for (const [width,height] of [[375,667],[390,844],[430,932],[844,390],[768,1024],[1280,900]]) {
    await page.setViewportSize({width,height});
    expect(await page.locator("body").evaluate(element=>element.scrollWidth<=window.innerWidth)).toBeTruthy();
  }
});

test("Week keeps completion and logging actions compact without changing their state-specific access", async ({page}) => {
  await page.clock.install({time:new Date("2026-11-05T12:00:00")});
  await page.setViewportSize({width:375,height:812});
  await page.addInitScript(() => localStorage.setItem("rowing-plan-session-v1",JSON.stringify({athleteId:"compact-athlete",planId:"compact-week-plan"})));
  const session=(date:string,day:string,session_id:string,actual?:Record<string,unknown>) => ({date,day,session_id,mode:session_id==="RACE"?"race":"erg",title:session_id==="RACE"?"Race":"Independent row",band:session_id==="RACE"?"RACE":"UT2",structure:"Easy aerobic row",total_cardio_minutes:45,rowing_minutes:45,rating:"18–20 spm",hr_range:"120–140 bpm",session_role:session_id==="RACE"?"RACE":"AEROBIC_BASE",actual});
  const quick={provenance:"completed_as_planned",status:"completed",actual_duration_min:45,actual_intensity:"UT2",rpe:3};
  const modified={provenance:"logged",status:"modified",actual_duration_min:30,actual_intensity:"UT1",rpe:6};
  const days=[
    {date:"2026-11-02",day:"Monday",state:"no_additional_session" as const,sessions:[session("2026-11-02","Monday","quick",quick)]},
    {date:"2026-11-03",day:"Tuesday",state:"no_additional_session" as const,sessions:[session("2026-11-03","Tuesday","incomplete")]},
    {date:"2026-11-04",day:"Wednesday",state:"no_additional_session" as const,sessions:[session("2026-11-04","Wednesday","modified",modified)]},
    {date:"2026-11-05",day:"Thursday",state:"no_additional_session" as const,sessions:[session("2026-11-05","Thursday","RACE")]},
    {date:"2026-11-06",day:"Friday",state:"no_additional_session" as const,sessions:[session("2026-11-06","Friday","future")]},
    {date:"2026-11-07",day:"Saturday",state:"designated_rest" as const,sessions:[]},
  ];
  const plan={sessions:days.flatMap(day=>day.sessions),phases:[]};
  await page.route("**/api/v1/plans/compact-week-plan",route=>route.fulfill({contentType:"application/json",body:JSON.stringify({plan_id:"compact-week-plan",athlete_id:"compact-athlete",version_number:1,plan_needs_update:false,plan})}));
  await page.route("**/api/v1/plans/compact-week-plan/week**",route=>route.fulfill({contentType:"application/json",body:JSON.stringify({plan_needs_update:false,plan_version:1,week_start:"2026-11-02",days})}));
  await page.route("**/api/v1/plans/compact-week-plan/today**",route=>route.fulfill({contentType:"application/json",body:JSON.stringify({plan_needs_update:false,plan_version:1,date:"2026-11-05",state:"no_additional_session",sessions:[session("2026-11-05","Thursday","today")]})}));
  await page.goto("/week?week=2026-11-02");
  const cards=page.locator(".week-card");
  const quickCard=cards.nth(0), incomplete=cards.nth(1), modifiedCard=cards.nth(2), race=cards.nth(3), future=cards.nth(4);
  await expect(incomplete.getByRole("button",{name:"Mark workout completed as planned"})).toHaveText("Done as planned");
  await expect(incomplete.getByRole("button",{name:"Log session for this workout"})).toHaveText("Log");
  await expect(incomplete.getByRole("link",{name:"View workout details for Aerobic base"})).toHaveText("Details");
  await expect(quickCard.getByRole("button",{name:"Undo completed as planned"})).toHaveText("✓ Done");
  await expect(quickCard.getByRole("button",{name:"Edit logged session for this workout"})).toHaveText("Add details");
  await expect(quickCard.getByRole("link",{name:"View workout details for Aerobic base"})).toBeVisible();
  await expect(modifiedCard.getByText(/Completed.*modified/i)).toBeVisible();
  await expect(modifiedCard.getByRole("button",{name:"Edit logged session for this workout"})).toHaveText("Edit");
  await expect(modifiedCard.getByRole("link",{name:"View workout details for Aerobic base"})).toBeVisible();
  await expect(future.getByRole("link",{name:"View workout details for Aerobic base"})).toBeVisible();
  await expect(future.getByRole("button")).toHaveCount(0);
  await expect(race.getByRole("link",{name:"View workout details for Race"})).toBeVisible();
  await expect(race.getByRole("button")).toHaveCount(0);
  await expect(page.locator(".week-empty.designated_rest").getByRole("button",{name:"Record session"})).toBeVisible();
  await expect(incomplete.locator(".week-actions")).toHaveClass(/week-actions/);
  await expect(incomplete.locator(".week-action-details")).toHaveClass(/week-action-details/);
  expect(await incomplete.locator(".week-actions").evaluate(element=>getComputedStyle(element).display)).toBe("flex");
  expect(await incomplete.locator(".week-actions .week-action").evaluateAll(items=>items.every(item=>getComputedStyle(item).width!=="100%"))).toBeTruthy();
  expect(await page.locator("body").evaluate(element=>element.scrollWidth<=window.innerWidth)).toBeTruthy();
  await page.goto("/");
  await expect(page.locator(".session-card .week-actions")).toHaveCount(0);
});

test("independent rowing sessions expose the shared detailed actual log without coach-only labels", async ({page},testInfo) => {
  await page.setViewportSize({width:390,height:844});
  const weekResponse=page.waitForResponse(value=>value.request().method()==="GET"&&/\/plans\/[^/]+\/week\?/.test(value.url()),{timeout:10000}).catch(()=>null);
  await page.goto("/week?week=2026-09-14"); // stable in-plan fixture week
  const response=await weekResponse;
  let inventory:Record<string,unknown>={requested_week:"2026-09-14",week_response_received:Boolean(response)};
  if(response){const body=await response.json();const sessions=(body.days??[]).flatMap((day:any)=>day.sessions??[]);
    inventory={...inventory,status:response.status(),returned_week:body.week_start??null,plan_version:body.plan_version??null,session_count:sessions.length,dates:[...new Set(sessions.map((item:any)=>item.date))],roles:sessions.map((item:any)=>item.session_role??null),independent_rowing_count:sessions.filter((item:any)=>item.rowing_minutes>0&&!item.coached&&item.session_id!=="RACE").length};}
  await testInfo.attach("week-inventory.json",{body:JSON.stringify(inventory,null,2),contentType:"application/json"});
  const independent=page.locator(".week-card:not(.coaching):not(.strength):not(.race)").first();
  await expect(independent).toBeVisible();
  await independent.getByRole("button",{name:"Log session"}).click();
  await expect(page.getByRole("heading",{name:"Log session"})).toBeVisible();
  await page.getByRole("button",{name:"Add session details"}).click();
  await expect(page.getByLabel("Session notes")).toBeVisible();
  await expect(page.getByText("Coach cues",{exact:true})).toHaveCount(0);
  await page.getByLabel("Actual duration").fill("60");
  await page.getByLabel("Repetitions").fill("2");
  await page.getByLabel("Work duration").fill("8");
  await page.getByLabel("Intensity").nth(1).selectOption("AT");
  const request=page.waitForRequest(value=>value.method()==="POST"&&value.url().includes("/sessions/")&&value.url().endsWith("/log"));
  await page.getByRole("button",{name:"Save session"}).click();
  const payload=JSON.parse((await request).postData()||"{}");
  expect(payload.actual_segments[0].duration_seconds).toBe(480);
  expect(payload.actual_segments[0].repetitions).toBe(2);
  await expect(page.getByText("16 min quality")).toBeVisible();
  expect(await page.locator("body").evaluate(element=>element.scrollWidth<=window.innerWidth)).toBeTruthy();
});

test("Week navigation advances within the saved PlanVersion and preserves its URL week", async ({page}) => {
  await page.goto("/week?week=2026-09-14");
  await expect(page.locator(".week-nav b")).not.toHaveText("Plan week");
  await expect(page.getByText("Previous week")).toBeEnabled();
  const first=await page.locator(".week-nav b").innerText();
  await page.getByText("Next week").click();
  await expect(page.locator(".week-nav b")).not.toHaveText(first);
  const second=await page.locator(".week-nav b").innerText();
  await expect(page).toHaveURL(/week=\d{4}-\d{2}-\d{2}/);
  await page.reload();
  await expect(page.locator(".week-nav b")).toHaveText(second);
  await page.getByText("Previous week").click();
  await expect(page.locator(".week-nav b")).toHaveText(first);
});

test("Week navigation retains a trailing calendar week with no materialized sessions", async ({page}) => {
  await page.addInitScript(() => localStorage.setItem("rowing-plan-session-v1",JSON.stringify({athleteId:"calendar-athlete",planId:"calendar-plan"})));
  const calendar_days=Array.from({length:21},(_,offset)=>{const day=new Date("2026-10-27T12:00:00");day.setDate(day.getDate()+offset);return {date:day.toISOString().slice(0,10),state:"no_additional_session"};});
  const session={date:"2026-11-09",day:"Monday",session_id:"UT2",mode:"erg",title:"Easy aerobic row",band:"UT2",structure:"40 min",total_cardio_minutes:40,rowing_minutes:40,session_role:"AEROBIC_BASE"};
  await page.route("**/api/v1/plans/calendar-plan",route=>route.fulfill({contentType:"application/json",body:JSON.stringify({plan_id:"calendar-plan",athlete_id:"calendar-athlete",version_number:1,plan_needs_update:false,plan:{sessions:[session],calendar_days,phases:[]}})}));
  await page.route("**/api/v1/plans/calendar-plan/week**",route=>route.fulfill({contentType:"application/json",body:JSON.stringify({plan_needs_update:false,plan_version:1,week_start:"2026-11-16",days:Array.from({length:7},(_,offset)=>({date:`2026-11-${String(16+offset).padStart(2,"0")}`,day:"Monday",state:"no_additional_session",sessions:[]}))})}));
  await page.goto("/week?week=2026-11-09");
  await page.getByRole("button",{name:"Next week"}).click();
  await expect(page.locator(".week-nav b")).toContainText("Nov 16");
  await expect(page.getByText("No planned sessions").first()).toBeVisible();
  await expect(page.getByRole("button",{name:"Next week"})).toBeDisabled();
});

test("Week defaults to the browser-local current week while explicit links stay authoritative", async ({page}) => {
  await page.clock.install({time:new Date("2026-09-11T12:00:00")});
  await page.goto("/week?week=2026-08-31");
  await expect(page.locator(".week-nav b")).toContainText("Aug 31");
  await page.getByRole("link",{name:"Week",exact:true}).click();
  await expect(page.locator(".week-nav b")).toContainText("Sep 7");
  await page.goto("/week?week=2026-09-14");
  await expect(page.locator(".week-nav b")).toContainText("Sep 14");
  await page.goto("/week?week=2026-08-31");
  await page.getByRole("button",{name:"This week",exact:true}).click();
  await expect(page.locator(".week-nav b")).toContainText("Sep 7");
});

test("Season recovers a missing local plan ID from the selected athlete", async ({page}) => {
  await page.goto("/profile");
  await expect(page.getByText("Synthetic Step 6B Rower")).toBeVisible();
  const session=await page.evaluate(() => JSON.parse(localStorage.getItem("rowing-plan-session-v1")||"{}"));
  await page.evaluate(value => localStorage.setItem("rowing-plan-session-v1",JSON.stringify({...value,planId:"missing-plan"})),session);
  await page.goto("/season");
  await expect(page.getByRole("heading",{name:"Season arc"})).toBeVisible();
  expect(await page.evaluate(() => JSON.parse(localStorage.getItem("rowing-plan-session-v1")||"{}").planId)).not.toBe("missing-plan");
});

test("Season keeps a loaded PlanVersion when selected-profile metadata fails", async ({page}) => {
  let regenerations=0, accountProfileReads=0;
  page.on("request", request => { if (request.method()==="POST" && request.url().includes("/plans/generate")) regenerations++; if (request.url().endsWith("/account/athlete")) accountProfileReads++; });
  await page.goto("/profile");
  await expect(page.getByText("Synthetic Step 6B Rower")).toBeVisible();
  const session=await page.evaluate(() => JSON.parse(localStorage.getItem("rowing-plan-session-v1")||"{}"));
  accountProfileReads=0;
  await page.route(`**/api/v1/athletes/${session.athleteId}`, route => route.fulfill({status:500,body:"profile metadata unavailable"}));
  await page.goto("/season");
  await expect(page.getByRole("heading",{name:"Season arc"})).toBeVisible();
  await expect(page.getByText("Training season")).toBeVisible();
  expect(accountProfileReads).toBe(0);
  expect(regenerations).toBe(0);
});

test("Season reserves error and empty states for required PlanVersion failures", async ({page}) => {
  await page.goto("/profile");
  await expect(page.getByText("Synthetic Step 6B Rower")).toBeVisible();
  const session=await page.evaluate(() => JSON.parse(localStorage.getItem("rowing-plan-session-v1")||"{}"));
  await page.evaluate(value => localStorage.setItem("rowing-plan-session-v1",JSON.stringify({...value,planId:"forced-plan-id"})),session);
  await page.route("**/api/v1/plans/forced-plan-id", route => route.fulfill({status:500,body:"plan unavailable"}));
  await page.goto("/season");
  await expect(page.getByText("Couldn’t load this season. Please try again.")).toBeVisible();
  await page.unroute("**/api/v1/plans/forced-plan-id");
  await page.evaluate(() => { const saved=JSON.parse(localStorage.getItem("rowing-plan-session-v1")||"{}"); localStorage.setItem("rowing-plan-session-v1",JSON.stringify({...saved,planId:""})); });
  await page.route(`**/api/v1/athletes/${session.athleteId}/plans/latest`, route => route.fulfill({status:404,body:"No PlanVersion exists"}));
  await page.goto("/season");
  await expect(page.getByText("No Plan Version Exists Yet")).toBeVisible();
});

test("Season roadmap uses the saved PlanVersion and links to its weeks", async ({page}) => {
  let regenerations=0;
  page.on("request", request => { if (request.method()==="POST" && request.url().includes("/plans/generate")) regenerations++; });
  await page.goto("/profile");
  await expect(page.getByText("Synthetic Step 6B Rower")).toBeVisible();
  await page.goto("/season");
  await expect(page.getByRole("heading",{name:"Season arc"})).toBeVisible();
  await expect(page.getByRole("heading",{name:"Weekly rowing minutes"})).toBeVisible();
  await expect(page.getByText("Final planned rowing minutes only; strength and optional cardio are excluded.")).toBeVisible();
  await expect(page.getByText(/peak \/ key race/)).toBeVisible();
  const links=page.locator("a.season-week");
  await expect(links).toHaveCount(10);
  await links.nth(2).click();
  await expect(page).toHaveURL(/\/week\?week=2026-09-14/);
  await expect(page.locator(".week-nav b")).toContainText("Sep 14");
  expect(regenerations).toBe(0);
  for (const [width,height] of [[375,667],[390,844],[430,932],[844,390],[768,1024],[1280,900]]) { await page.setViewportSize({width,height}); expect(await page.locator("body").evaluate(element=>element.scrollWidth<=window.innerWidth)).toBeTruthy(); }
});

test("Season renders additive phase types and never exposes internal phase IDs", async ({page}) => {
  const rawId="671f046f-76f3-5164-9ab5-ffc4fef3c5e4";
  const plan={
    sessions:[
      {date:"2026-08-31",day:"Monday",phase:rawId,phase_type:"general_preparation",mode:"erg",session_id:"UT2",title:"Aerobic base",band:"UT2",total_cardio_minutes:60,rowing_minutes:60,structure:"Easy aerobic rowing."},
      {date:"2026-09-02",day:"Wednesday",phase:rawId,phase_type:"race_specific_preparation",mode:"on_water",session_id:"COACHED",title:"Coached row",band:"UT2",total_cardio_minutes:30,rowing_minutes:30,structure:"Coach-led rowing."},
      {date:"2026-09-07",day:"Monday",phase:rawId,phase_type:"taper",mode:"erg",session_id:"UT2",title:"Easy taper row",band:"UT2",total_cardio_minutes:40,rowing_minutes:40,structure:"Easy rowing."},
      {date:"2026-09-08",day:"Tuesday",phase:rawId,mode:"strength",session_id:"LIFT",title:"Heavy lifting",band:"STRENGTH",total_cardio_minutes:0,structure:"Strength."},
      {date:"2026-09-14",day:"Monday",phase:rawId,mode:"erg",session_id:"UT2",title:"Legacy aerobic row",band:"UT2",total_cardio_minutes:45,rowing_minutes:45,structure:"Easy rowing."},
    ],
    phases:[{date:"2026-08-31",phase:rawId,phase_type:"general_preparation"}],
  };
  await page.addInitScript(() => localStorage.setItem("rowing-plan-session-v1",JSON.stringify({athleteId:"athlete-1",planId:"plan-1"})));
  await page.route("**/api/v1/plans/plan-1",route=>route.fulfill({contentType:"application/json",body:JSON.stringify({plan_id:"plan-1",athlete_id:"athlete-1",version_number:1,plan_needs_update:false,plan})}));
  await page.route("**/api/v1/athletes/athlete-1",route=>route.fulfill({contentType:"application/json",body:JSON.stringify({athlete_id:"athlete-1",athlete_profile:{season:{season_name:"Display contract",start_date:"2026-08-31",end_date:"2026-09-13"}},profile_revision:1})}));
  await page.route("**/api/v1/plans/plan-1/season",route=>route.fulfill({contentType:"application/json",body:JSON.stringify({current_phase:{date:"2026-08-31",phase:rawId,phase_id:rawId,phase_type:"general_preparation"},transitions:[]})}));

  await page.goto("/season");
  await expect(page.locator(".season-header p").filter({hasText:"Current phase:"})).toContainText("General Preparation");
  await expect(page.locator(".phase-bar")).toContainText("General");
  await expect(page.locator("a.season-week").first()).toContainText("General Preparation → Race Specific Preparation");
  await expect(page.locator("a.season-week").first()).toContainText("90 min rowing · Strength ×0 · Coaching ×1");
  await expect(page.locator("a.season-week").nth(1).locator("h3")).toHaveCount(1);
  await expect(page.locator("a.season-week").nth(2).locator("h3")).toHaveCount(0);
  await expect(page.getByText(/peak \/ key race/)).toBeVisible();
  await expect(page.locator("body")).not.toContainText(rawId);
});

test("Onboarding recovers the account athlete when this origin has no local session", async ({page}) => {
  let creates=0;
  page.on("request", request => { if (request.method()==="POST" && request.url().endsWith("/athletes")) creates++; });
  await page.goto("/");
  await page.evaluate(() => localStorage.clear());
  await page.goto("/onboarding");
  await expect(page).toHaveURL(/\/profile/);
  await expect(page.getByText("Synthetic Step 6B Rower")).toBeVisible();
  expect(creates).toBe(0);
});

test("explicit duplicate-profile selection remains active through Profile navigation and reload", async ({page}) => {
  let creates=0;
  page.on("request", request => { if (request.method()==="POST" && request.url().endsWith("/athletes")) creates++; });
  const accountResponse=page.waitForResponse(response => response.url().endsWith("/account/athlete") && response.status()===200);
  await page.goto("/profile");
  const account=await (await accountResponse).json();
  const selectedId=account.athlete_id;
  await page.evaluate(() => localStorage.clear());
  const selected={athlete_id:selectedId,updated_at:"2026-09-05T00:00:00Z",display_name:"Chosen full profile",season_name:"Fall",season_start:"2026-09-01",season_end:"2026-11-08",race_count:2,recurring_activity_count:4,performance_test_count:3,plan_id:""};
  await page.route("**/api/v1/account/athletes", route => route.fulfill({contentType:"application/json",body:JSON.stringify({athletes:[{...selected,athlete_id:"other-1",display_name:"Older profile"},selected,{...selected,athlete_id:"other-3",display_name:"Another profile"},{...selected,athlete_id:"other-4",display_name:"Fourth profile"}]})}));
  await page.goto("/onboarding");
  await expect(page.getByText("We found more than one rowing profile")).toBeVisible();
  await page.getByRole("button",{name:"Use this profile"}).nth(1).click();
  await expect(page).toHaveURL(/\/profile/);
  await expect(page.getByText("Synthetic Step 6B Rower")).toBeVisible();
  expect(await page.evaluate(() => JSON.parse(localStorage.getItem("rowing-plan-session-v1")||"{}").athleteId)).toBe(selectedId);
  await page.reload();
  await expect(page.getByText("Synthetic Step 6B Rower")).toBeVisible();
  expect(creates).toBe(0);
});

test("Profile scheduling editor keeps weekday labels clickable and preserves alternate-aerobic mode", async ({page}) => {
  await page.setViewportSize({width:375,height:812});
  await page.goto("/profile");
  const strength=page.locator(".activity-card").filter({hasText:"STRENGTH"});
  await strength.getByRole("button",{name:"Edit scheduling"}).click();
  const preferred=page.getByRole("group",{name:"Preferred days"});
  const monday=preferred.getByRole("checkbox",{name:"Monday"});
  await expect(monday).toBeChecked();
  for (const [width,height] of [[375,667],[390,844],[430,932],[844,390],[768,1024],[1280,900]]) {
    await page.setViewportSize({width,height});
    expect(await page.locator(".day-choice").evaluateAll(rows => rows.every(row => {
      const input=row.querySelector("input")?.getBoundingClientRect(), text=row.querySelector("span")?.getBoundingClientRect();
      return Boolean(input && text && input.left < text.left && Math.abs(input.top-text.top) < 14);
    }))).toBeTruthy();
  }
  await preferred.getByText("Monday",{exact:true}).click();
  await expect(monday).not.toBeChecked();
  await preferred.getByText("Monday",{exact:true}).click();
  await expect(monday).toBeChecked();
  await expect(page.getByText("Alternate aerobic after strength")).toBeVisible();
  await expect(page.getByLabel("Typical strength session duration")).toHaveValue("60");
  await page.getByLabel("Typical strength session duration").fill("45");
  await page.getByLabel("Plan setting").selectOption("planned");
  await page.getByRole("button",{name:"Save activity"}).click();
  await expect(page.getByRole("status")).toContainText("Training schedule saved");
  await strength.getByRole("button",{name:"Edit scheduling"}).click();
  await expect(page.getByRole("group",{name:"Preferred days"}).getByRole("checkbox",{name:"Monday"})).toBeChecked();
  await expect(page.getByLabel("Typical strength session duration")).toHaveValue("45");
  await expect(page.getByLabel("Plan setting")).toHaveValue("planned");
});

test("Race editor distinguishes event dates, competition dates, and course practice", async ({page}) => {
  await page.goto("/profile");
  await page.getByRole("button",{name:"Add race"}).click();
  await page.getByLabel("Race name").fill("Two-day course event");
  await page.getByLabel("Event start date").fill("2026-10-16");
  await page.getByLabel("Event end date").fill("2026-10-17");
  const competition=page.getByRole("group",{name:"Actual competition day(s)"}).locator('input[type="checkbox"]');
  const practice=page.getByRole("group",{name:"Optional event sessions"}).locator('input[type="checkbox"]');
  await competition.nth(0).uncheck();
  await competition.nth(1).check();
  await practice.nth(0).check();
  await page.getByRole("button",{name:"Save race"}).click();
  await expect(page.getByRole("status")).toContainText("Race saved");
});
