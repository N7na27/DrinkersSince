"""Build the web version of the deck (docs/index.html) from deck-source/.

Run from the repo root:  python3 docs/build.py
It copies every picture and video the slides use into docs/assets/ and writes docs/index.html.
GitHub Pages serves the docs/ folder.
"""
import json, os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "deck-source")
OUT = os.path.join(ROOT, "docs")
A = os.path.join(ROOT, "deck-assets")

# asset id in the Claude deck -> local file
BLOBS = {
    "0f4579b82ecb2eb8f061f175b811b084": "who-drank-heading.png",
    "13923cf9966cfc4104e8d517e6aa8566": "transition-wordmark.png",
    "8093f33bb50fa61949dc2d35ca571369": "transition-credits.png",
    "80fe6bdb010e29e197c995e19e7d0f82": "transition-bottle.png",
    "d1e5cbf590e19ddb3f792ff5a13c0b7b": "transition-fossil-bg.png",
    "a1b17a7f0b1036637ad762e5f4f275e2": "title-cover-frame1.png",
    "7c4b0237ae686f7d6e3c98545855f3a1": "new-cap.png",
    "ad9884a683e405caa4f2c21657b3148c": "runners-poster-v2.png",
    "a5c2341f247185abfb8ea3d67c08a83a": "frame7-caps/0-who.png",
    "30847305a610dc09439a22bdcf3c787f": "frame7-caps/1-mansa-musa.png",
    "b15052696292f8ec53071d7311e11843": "frame7-caps/2-cleopatra.png",
    "177aa7fdc2c315e2b8a3841896e73f25": "frame7-caps/3-louis-xiv.png",
    "fb71c9a2ff380d097b2eab98d8f87657": "frame7-caps/4-queen-victoria.png",
    "e8f863a13cbac67d5f184181dd09198c": "frame7-caps/5-julius-caesar.png",
    "e96459d99698df5ec131afe01de5fe32": "frame7-caps/6-charles-darwin.png",
    "e170b5f7d83f870b6537218d33442a12": "frame7-caps/7-mary-anning.png",
    "28233a44b6feea691aaf8d2df48c5bfb": "ty-start.png",
    "774baaf6ded74fc48b2bce3ef1cca5fa": "ty-fossil.png",
    "1aab38b61c7ad7224ae8acf2a42dddea": "ty-title.png",
    "c025999029e79b75bc65c11e6d15860a": "ty-logo.png",
    "c86d1e34bfd73e0ee02e85dae52cf490": "film-1-still.jpg",
    "a4841c0755423887d78650c726393fbb": "film-1.mp4",
    "fc663560764e21149b3b3e82f80bf46b": "cap-twist-still.png",
    "f5bdccfd895923290650b14d0fb29a92": "cap-twist.mp4",
    "6fa9f611fe1dc06beb57e64fa9ec37f0": "film-2-still.jpg",
    "6c782e85e307171d75fb4c0d8d0642b7": "film-2.mp4",
}
# the magazine video and its still change whenever it is re-rendered; match them by role, not id
MAGAZINE = {"video": "magazine-flip.mp4", "still": "magazine-flip-still.png"}

deck = json.load(open(os.path.join(SRC, "deck.json")))
css = open(os.path.join(SRC, "deck.css")).read()

os.makedirs(os.path.join(OUT, "assets"), exist_ok=True)
missing = []

def asset(name):
    src = os.path.join(A, name)
    if not os.path.exists(src):
        missing.append(name)
        return "assets/" + os.path.basename(name)
    dst = os.path.join(OUT, "assets", os.path.basename(name))
    if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
        shutil.copy2(src, dst)
    return "assets/" + os.path.basename(name)

slides = []
for sid in deck["order"]:
    h = open(os.path.join(SRC, "slides", sid + ".html")).read()
    h = re.sub(r"<aside>.*?</aside>", "", h, flags=re.S)
    if sid == "magazine":
        h = re.sub(r'src="/_blob/[0-9a-f]+"', 'src="%s"' % asset(MAGAZINE["still"]), h, count=1)
        h = re.sub(r'data-video="/_blob/[0-9a-f]+"', 'data-video="%s"' % asset(MAGAZINE["video"]), h, count=1)
    def rep(m):
        bid = m.group(1)
        if bid not in BLOBS:
            missing.append(bid)
            return m.group(0)
        return asset(BLOBS[bid])
    h = re.sub(r"/_blob/([0-9a-f]+)", rep, h)
    slides.append(h.strip())

fonts = sorted({f["href"] for f in deck.get("faces", {}).values() if "href" in f})

page = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
%(fonts)s
<style>
html,body{margin:0;height:100%%;background:#000;overflow:hidden}
#stage{position:absolute;left:50%%;top:50%%;width:1920px;height:1080px;transform-origin:0 0}
#stage>section{position:absolute;inset:0;width:1920px;height:1080px;overflow:hidden;visibility:hidden;opacity:0}
#stage>section.on{visibility:visible;opacity:1}
#stage>section.leaving{visibility:visible;opacity:0;transition:opacity 600ms ease}
#stage>section.cut{transition:none}
#stage>section:not(.on) *{animation-play-state:paused!important}
video.clip{display:block}
.playhint{position:absolute;left:50%%;top:50%%;width:120px;height:120px;margin:-60px 0 0 -60px;border-radius:60px;background:rgba(0,0,0,.45);pointer-events:none}
.playhint:after{content:"";position:absolute;left:48px;top:36px;border-left:38px solid #fff;border-top:24px solid transparent;border-bottom:24px solid transparent}
#hud{position:fixed;right:16px;bottom:12px;font:14px/1 system-ui,sans-serif;color:rgba(255,255,255,.55);user-select:none}
#hud button{background:none;border:1px solid rgba(255,255,255,.3);color:inherit;border-radius:4px;padding:4px 8px;margin-left:6px;cursor:pointer;font:inherit}
.frame{display:flex}
x-icon{display:block}
</style>
<style>
%(css)s
</style>
</head>
<body>
<div id="stage">
%(slides)s
</div>
<div id="hud"><span id="count"></span><button id="fs" title="Full screen (F)">Full screen</button></div>
<script>
(function(){
  var stage=document.getElementById('stage');
  var slides=[].slice.call(stage.children);
  var idx=0, timers=[];
  function fit(){
    var s=Math.min(innerWidth/1920, innerHeight/1080);
    stage.style.transform='scale('+s+') translate(-50%%,-50%%)';
  }
  addEventListener('resize',fit); fit();

  // turn each picture that names a clip into a video element
  slides.forEach(function(sec){
    [].slice.call(sec.querySelectorAll('img[data-video]')).forEach(function(img){
      var v=document.createElement('video');
      v.className=img.className+' clip';
      v.setAttribute('style',img.getAttribute('style')||'');
      v.poster=img.getAttribute('src');
      v.src=img.getAttribute('data-video');
      v.playsInline=true; v.preload='auto';
      v.muted=img.getAttribute('data-video-sound')!=='on';
      v.loop=img.getAttribute('data-video-loop')!=='off';
      v.dataset.start=img.getAttribute('data-video-start')||'slide';
      v.dataset.delay=img.getAttribute('data-video-delay')||'0';
      v.setAttribute('aria-label',img.getAttribute('alt')||'');
      img.parentNode.replaceChild(v,img);
    });
  });

  function videos(sec){return [].slice.call(sec.querySelectorAll('video.clip'));}
  function waiting(sec){return videos(sec).filter(function(v){return v.dataset.start==='click'&&v.dataset.played!=='1';});}

  function restart(sec){
    // replay every CSS animation on the slide from its start
    var els=[sec].concat([].slice.call(sec.querySelectorAll('*')));
    els.forEach(function(el){
      if(el.getAnimations){el.getAnimations().forEach(function(a){a.cancel();a.play();});}
    });
  }

  function hint(v,show){
    var h=v.parentNode.querySelector('.playhint[data-for="'+v.src+'"]');
    if(show&&!h){h=document.createElement('div');h.className='playhint';h.dataset.for=v.src;
      var r=v.getBoundingClientRect(),sr=stage.getBoundingClientRect(),s=sr.width/1920;
      h.style.left=((r.left-sr.left+r.width/2)/s)+'px';h.style.top=((r.top-sr.top+r.height/2)/s)+'px';
      v.parentNode.appendChild(h);}
    if(!show&&h)h.remove();
  }

  function play(v){v.dataset.played='1';hint(v,false);v.currentTime=0;var p=v.play();if(p&&p.catch)p.catch(function(){v.muted=true;v.play();});}

  function show(n,instant){
    if(n<0||n>=slides.length)return;
    timers.forEach(clearTimeout);timers=[];
    var prev=slides[idx], next=slides[n];
    if(prev!==next){
      videos(prev).forEach(function(v){v.pause();});
      var how=(n>idx?prev.getAttribute('data-transition'):next.getAttribute('data-transition'))||'';
      var fade=!instant&&how==='fade';
      prev.classList.remove('on');
      prev.classList.toggle('cut',!fade);
      prev.classList.add('leaving');
      setTimeout(function(){prev.classList.remove('leaving','cut');}, fade?650:0);
    }
    idx=n; next.classList.add('on');
    restart(next);
    videos(next).forEach(function(v){
      v.pause(); v.currentTime=0; v.dataset.played='0'; hint(v,false);
      if(v.dataset.start==='click'){
        timers.push(setTimeout(function(){hint(v,true);}, 1400));
      } else {
        timers.push(setTimeout(function(){play(v);}, parseFloat(v.dataset.delay)*1000));
      }
    });
    document.getElementById('count').textContent=(n+1)+' / '+slides.length;
    history.replaceState(null,'','#'+(n+1));
  }

  function forward(){
    var w=waiting(slides[idx]);
    if(w.length){play(w[0]);return;}
    show(idx+1);
  }
  function back(){show(idx-1,true);}

  addEventListener('keydown',function(e){
    if(['ArrowRight','ArrowDown','PageDown',' ','Enter'].indexOf(e.key)>=0){e.preventDefault();forward();}
    else if(['ArrowLeft','ArrowUp','PageUp','Backspace'].indexOf(e.key)>=0){e.preventDefault();back();}
    else if(e.key==='Home'){show(0,true);} else if(e.key==='End'){show(slides.length-1,true);}
    else if(e.key==='f'||e.key==='F'){toggleFs();}
  });
  stage.addEventListener('click',forward);
  function toggleFs(){if(document.fullscreenElement)document.exitFullscreen();else document.documentElement.requestFullscreen&&document.documentElement.requestFullscreen();}
  document.getElementById('fs').addEventListener('click',function(e){e.stopPropagation();toggleFs();});

  var start=parseInt((location.hash||'#1').slice(1),10)-1;
  idx=isNaN(start)?0:Math.max(0,Math.min(slides.length-1,start));
  show(idx,true);
})();
</script>
</body>
</html>
""" % {
    "title": deck.get("title", "Deck"),
    "fonts": "\n".join('<link rel="stylesheet" href="%s">' % f for f in fonts),
    "css": css,
    "slides": "\n".join(slides),
}
open(os.path.join(OUT, "index.html"), "w").write(page)
open(os.path.join(OUT, ".nojekyll"), "w").write("")
print("slides", len(slides))
if missing:
    print("MISSING (put these in deck-assets/ and run again):", sorted(set(missing)))
