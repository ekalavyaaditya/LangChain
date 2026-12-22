const idea=document.querySelector("#idea"), count=document.querySelector("#count");
const createButton=document.querySelector("#create"), errorBox=document.querySelector("#error");
const coverLoading=document.querySelector("#cover-loading");
const empty=document.querySelector("#empty"), loading=document.querySelector("#loading");
const result=document.querySelector("#result"), storyText=document.querySelector("#story-text");
const storyList=document.querySelector("#story-list");
let currentStory="", savedStories=[], coverRequestId=0;
idea.addEventListener("input",()=>{count.textContent=String(idea.value.length).replace(/\B(?=(\d{3})+(?!\d))/g,",")+" / 3,000";});
document.querySelectorAll(".suggestions button").forEach(button=>button.addEventListener("click",()=>{idea.value=button.textContent;idea.dispatchEvent(new Event("input"));idea.focus();}));
function showStory(story, metadata={}, model="", finish=""){
 currentStory=story;
 const requestId=++coverRequestId;
 document.querySelector("#cover-image").removeAttribute("src");
 document.querySelector("#story-cover").hidden=true;
 storyText.textContent=story;
 const details=document.querySelector("#llm-details");
 details.replaceChildren();
 const title=document.createElement("h3");title.textContent="Model details";details.append(title);
 const hasUsage=Object.keys(metadata||{}).length>0;
 if(!hasUsage&&!model&&!finish){
  const note=document.createElement("span");
  note.className="metadata-note";
  note.textContent="Token usage was not saved for this older story. Generate a new story to capture the available Gemini details.";
  details.append(note);
 }
 const values=[
  ["Model",model||"Not provided"],
  ["Input tokens",metadata.promptTokenCount],
  ["Output tokens",metadata.candidatesTokenCount],
  ["Total tokens",metadata.totalTokenCount],
  ["Thought tokens",metadata.thoughtsTokenCount],
  ["Cached tokens",metadata.cachedContentTokenCount],
  ["Finish reason",finish||"Not provided"],
 ];
 values.forEach(([label,value])=>{if(value===undefined||value===null)return;const item=document.createElement("span");item.textContent=label+": "+value;details.append(item);});
 empty.hidden=true;loading.hidden=true;result.hidden=false;
 return requestId;
}
async function requestCover(story){
 coverLoading.hidden=false;
 try{
  const response=await fetch("/api/cover-prompts",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({story})});
  const data=await response.json();
  if(!response.ok)throw new Error(data.error||"Could not create the cover prompt.");
  if(!data.cover_prompt)throw new Error("Could not create the cover prompt.");
  return data.cover_prompt;
 }finally{coverLoading.hidden=true;}
}
function showCoverPrompt(coverPrompt){
 errorBox.replaceChildren();
 const message=document.createElement("span");message.textContent="Paste this prompt into an image generator to create the cover:";
 const prompt=document.createElement("textarea");prompt.className="cover-prompt";prompt.readOnly=true;prompt.rows=5;prompt.value=coverPrompt;
 const copyButton=document.createElement("button");copyButton.type="button";copyButton.textContent="Copy image prompt";
 copyButton.addEventListener("click",async()=>{try{await navigator.clipboard.writeText(prompt.value);copyButton.textContent="Copied";}catch{prompt.focus();prompt.select();copyButton.textContent="Select and copy";}});
 errorBox.append(message,prompt,copyButton);errorBox.hidden=false;
}
function renderStories(stories){
 document.querySelector("#library-count").textContent=stories.length+" "+(stories.length===1?"story":"stories");
 if(!stories.length){storyList.innerHTML='<div class="shelf-empty">Your shelf is waiting for its first story <span>✧</span></div>';return;}
 storyList.replaceChildren(...stories.map(item=>{
  const card=document.createElement("button");card.type="button";card.className="story-card";
  const date=document.createElement("small");date.textContent=new Date(item.created_at).toLocaleDateString(undefined,{month:"short",day:"numeric"});
  const prompt=document.createElement("strong");prompt.textContent=item.prompt;
  const preview=document.createElement("span");preview.textContent=String(item.story||"").replace(/\s+/g," ");
  card.append(date,prompt,preview);card.addEventListener("click",async()=>{errorBox.hidden=true;showStory(item.story,item.usage_metadata,item.model_version,item.finish_reason);document.querySelector("#story-panel").scrollIntoView({behavior:"smooth",block:"center"});try{showCoverPrompt(await requestCover(item.story));}catch(error){errorBox.textContent=error.message;errorBox.hidden=false;}});return card;
 }));
}
async function loadStories(){try{const response=await fetch("/api/stories");if(response.ok){savedStories=await response.json();renderStories(savedStories);}}catch{/* retry on next visit */}}
createButton.addEventListener("click",async()=>{
 const prompt=idea.value.trim();errorBox.hidden=true;
 if(!prompt){errorBox.textContent="Add a little idea first — even one sentence is enough.";errorBox.hidden=false;idea.focus();return;}
 createButton.disabled=true;empty.hidden=true;result.hidden=true;loading.hidden=false;
 try{
  const response=await fetch("/api/stories",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({prompt})});
  const data=await response.json();if(!response.ok)throw new Error(data.error||"Something went wrong. Try again.");
  showStory(data.story,data.usage_metadata,data.model_version,data.finish_reason);
  showCoverPrompt(await requestCover(data.story));
  savedStories=[data,...savedStories.filter(story=>story.id!==data.id)].slice(0,30);
  renderStories(savedStories);
 }catch(error){loading.hidden=true;empty.hidden=false;errorBox.textContent=error.message||"Could not reach the story maker. Try again.";errorBox.hidden=false;}
 finally{createButton.disabled=false;}
});
document.querySelector("#copy").addEventListener("click",async event=>{
 try{await navigator.clipboard.writeText(currentStory);event.currentTarget.textContent="Copied ✓";setTimeout(()=>{event.currentTarget.textContent="Copy story ↗";},1600);}
 catch{event.currentTarget.textContent="Select text to copy";}
});
loadStories();
