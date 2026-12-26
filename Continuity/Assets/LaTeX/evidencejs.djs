\begingroup\efdlspecials
\isdljstrue
\makeatletter
\obeyspaces\obeylines\let^^M=\jsR%
\catcode`\"=12%
\gdef\dljsevidencejsiii{%
var _thereisdjs=true;
function setEvidenceState(doc,id,discovered) {
var characterColour=["RGB",0.20,0.20,0.20];
var paleColour=["RGB",0.91,0.91,0.91];
var background=discovered?characterColour:paleColour;
var foreground=discovered?["RGB",1,1,1]:["RGB",0,0,0];
var profile=doc.getField(id+".profile");
var tracker=doc.getField(id+".tracker");
if(profile){profile.fillColor=background;profile.textColor=foreground;}
if(tracker){tracker.fillColor=background;tracker.textColor=foreground;}
}
function initializeEvidenceState(doc,id) {
var checkbox=doc.getField(id+".discovery");
if(!checkbox)return;
setEvidenceState(doc,id,checkbox.value!="Off");
}
}%
\endgroup
\begingroup 
\catcode`\<=12 
\catcode`\>=12 
\ccpdftex%
\input{dljscc.def}%
\immediate\pdfobj{ << /S/JavaScript/JS(\dljsevidencejsiii) >> }
\xdef\objevidencejsiii{\the\pdflastobj\space0 R}
\endgroup 
