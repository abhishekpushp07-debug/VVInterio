// GAL1 3D plan: model-viewer inside a web view. The GLB needs the session, so the page fetches it with the
// Bearer header and hands model-viewer a blob URL. Messages: "load" | "error"; "reset" puts the camera back.
export const orbitHtml = (url: string, auth: string) => `<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1">
<style>html,body{margin:0;height:100%;background:#EFEAE2}model-viewer{width:100%;height:100%}</style>
<script type="module" src="https://ajax.googleapis.com/ajax/libs/model-viewer/3.5.0/model-viewer.min.js"></script></head>
<body><model-viewer id="mv" camera-controls interaction-prompt="none" shadow-intensity="0.6" alt="3D plan"></model-viewer>
<script>
var mv=document.getElementById('mv'),ok=false;
function post(m){try{if(window.ReactNativeWebView)window.ReactNativeWebView.postMessage(m);else window.parent.postMessage({orbit:m},'*')}catch(e){}}
fetch(${JSON.stringify(url)},{headers:{Authorization:${JSON.stringify(auth)}}}).then(function(r){if(!r.ok)throw 0;return r.blob()}).then(function(b){mv.src=URL.createObjectURL(b)}).catch(function(){post('error')});
mv.addEventListener('load',function(){ok=true;post('load')});mv.addEventListener('error',function(){post('error')});
function reset(){mv.cameraOrbit='auto auto auto';mv.cameraTarget='auto auto auto';mv.fieldOfView='auto';if(mv.jumpCameraToGoal)mv.jumpCameraToGoal()}
window.addEventListener('message',function(e){if(e.data==='reset'||(e.data&&e.data.orbit==='reset'))reset()});
document.addEventListener('message',function(e){if(e.data==='reset')reset()});
setTimeout(function(){if(!ok)post('error')},20000);
</script></body></html>`;
