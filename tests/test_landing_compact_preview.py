"""Responsive hero and real link routing, without a browser."""
import json
import subprocess
from pathlib import Path

from tests.landing_render import _RENDER, render
from tests.node_ts import FRONTEND, NODE, needs_node


def exercise(module, body, props=None, export_name='default'):
    # Load the real component/module with the same TSX/asset loader used by
    # markup checks. Hook state is controlled so actual handlers can run.
    script = _RENDER.replace(
        'process.stdout.write(server.renderToStaticMarkup(React.createElement(component,input.props)));',
        'process.stdout.write(JSON.stringify((()=>{' + body + '})()));',
    )
    result = subprocess.run([NODE, '-e', script, str(FRONTEND)],
                            input=json.dumps({'module':module,'exportName':export_name,'props':props or {}}),
                            text=True, capture_output=True, timeout=30)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


@needs_node
def test_phone_links_lead_to_real_explanations_instead_of_hidden_demos():
    for module, props in [
        ('Hero',{'view':'app','title':'illumen'}),('WaysInSection',{}),('Close',{}),('Footer',{}),
    ]:
        tree=render(f'components/landing/{module}.tsx',props)
        full=tree.find_all('a',href='#win')
        phone=[a for a in tree.find_all('a') if 'compactOnly' in a.attrs.get('class','')]
        assert full and len(full)==len(phone), module
        assert all(a.attrs['href'] in ('#how-it-works','#where-it-goes') for a in phone)
        assert all('data-show' not in a.attrs for a in phone)
        assert all('demo' not in a.text.lower() for a in phone)
    hero=render('components/landing/Hero.tsx',{'view':'plugin','title':'terminal'})
    assert hero.find_all('a',href='#how-it-works')[0].text == 'How it works'


@needs_node
def test_only_narrow_windows_hide_the_demo_and_the_phone_preview_is_removed():
    src=Path(__file__).resolve().parent.parent/'frontend/src'
    hero=(src/'components/landing/Hero.module.css').read_text()
    kit=(src/'app/(landing)/page.module.css').read_text()
    query='@media (max-width: 760px)'
    assert query in hero and query in kit
    assert '@media (max-width: 760px), (max-height:' not in hero+kit
    assert '@media (min-width: 761px) and (max-height: 720px)' in hero
    tree=render('components/landing/Hero.tsx',{'view':'app','title':'illumen'})
    assert not tree.find_all(**{'data-phone-moment':None})
    assert 'Your context. In your hands.' not in tree.text
    assert not tree.find_all(id='context-preview')


ROUTING=r'''
  const cleanups=[];React.useEffect=fn=>{const done=fn();if(done)cleanups.push(done)};React.useRef=value=>({current:value});
  const compact=input.props.compact;
  let handler,scope=null,destination=null,focused=false,prevented=false,next=0,height=300;
  const frames=new Map();
  const heading={setAttribute(){},focus(options){focused=options.preventScroll}};
  const area={getBoundingClientRect:()=>({top:500,height}),querySelector:()=>heading};
  const root={scrollTop:100,clientHeight:compact?600:900,getBoundingClientRect:()=>({top:0}),scrollTo(value){destination=value.top}};
  const nav={closest:()=>root,getBoundingClientRect:()=>({height:68})};
  const full={getClientRects:()=>compact?[]:[{}],closest:()=>area};
  const small={...area,getClientRects:()=>compact?[{}]:[],closest:()=>area};
  global.document={getElementById:id=>({'win':full,'how-it-works':small}[id]),querySelector:()=>nav,
    addEventListener(type,fn){handler=fn},removeEventListener(){handler=null}};
  global.window={matchMedia:()=>({matches:false}),requestAnimationFrame(fn){frames.set(++next,fn);return next},cancelAnimationFrame(id){frames.delete(id)}};
  component('header',value=>{scope=value;height=compact?350:620});
  const anchor={getAttribute:()=>input.props.href,dataset:{show:'plugin'}};
  handler({target:{closest:()=>anchor},button:0,preventDefault(){prevented=true}});
  const beforeFrame=destination;
  for(const fn of frames.values())fn();frames.clear();
  const result={scope,beforeFrame,destination,focused,prevented};cleanups.forEach(fn=>fn());return result;
'''


@needs_node
def test_hidden_desktop_demo_links_land_on_the_phone_walkthrough():
    got=exercise('components/landing/useGlideLinks.ts',ROUTING,{'compact':True,'href':'#win'},'useGlideLinks')
    assert got == {'scope':None,'beforeFrame':520,'destination':520,'focused':True,'prevented':True}


@needs_node
def test_desktop_preview_links_wait_for_the_view_to_commit_before_centering():
    got=exercise('components/landing/useGlideLinks.ts',ROUTING,{'compact':False,'href':'#win'},'useGlideLinks')
    assert got == {'scope':'plugin','beforeFrame':None,'destination':426,'focused':True,'prevented':True}


@needs_node
def test_step_buttons_only_glide_where_the_figure_pins():
    got=exercise('components/landing/useActiveStep.ts',r'''
      const sizes=[[320,568],[375,900],[390,844],[430,932],[760,1000],[761,900],[1280,600],[1280,900]];
      return sizes.map(([width,height])=>{
        let scrolls=0,reads=0;
        global.window={innerHeight:height,matchMedia:query=>({matches:query.split(',').some(branch=>{
          const features=[...branch.matchAll(/max-(width|height):\s*(\d+)px/g)];
          return features.length>0 && features.every(m=>(m[1]==='width'?width:height)<=Number(m[2]));
        })})};
        global.getComputedStyle=()=>({top:'88px'});
        const root={scrollTop:400,getBoundingClientRect:()=>({top:0}),scrollTo(){scrolls++}};
        const stage={offsetHeight:494};
        const story={closest:()=>root,getBoundingClientRect(){reads++;return {top:100}}};
        const step={getBoundingClientRect(){reads++;return {top:600,height:300}}};
        const glided=component(1,{story:{current:story},stage:{current:stage},steps:{current:[null,step]}});
        return {width,height,glided,scrolls,reads};
      });
    ''',export_name='glideToStep')
    for result in got:
        pinned=result['height']>620 and not (result['width']<=760 and result['height']<=700)
        assert result['glided'] is pinned
        assert result['scrolls']==int(pinned)
        assert (result['reads']>0) is pinned


@needs_node
def test_server_markup_is_identical_with_compact_browser_globals_and_saved_old_design_choices():
    got=exercise('app/(landing)/page.tsx', r'''
      const first=server.renderToStaticMarkup(React.createElement(component,{}));
      const original=Math.exp;
      try {
        global.window={innerWidth:360,innerHeight:480,location:{search:'?hero=flashlight&palette=iris&mode=light'},matchMedia:()=>({matches:false})};
        global.localStorage={getItem:()=>'{"palette":"iris","mode":"light"}'};
        Math.exp=value=>original(value)*(1+Number.EPSILON);
        cache.clear();
        const again=load(path.join(root,'src/app/(landing)/page.tsx')).default;
        return server.renderToStaticMarkup(React.createElement(again,{}))===first;
      } finally {Math.exp=original;delete global.window;delete global.localStorage;}
    ''')
    assert got is True


@needs_node
def test_phone_section_links_align_the_visible_heading_below_the_nav():
    body=ROUTING.replace("global.window={matchMedia:()=>({matches:false})", "global.window={matchMedia:query=>({matches:query==='(max-width: 760px)'})")
    body=body.replace("const heading={setAttribute(){}", "const heading={getBoundingClientRect:()=>({top:572,height:20}),setAttribute(){}")
    got=exercise('components/landing/useGlideLinks.ts',body,{'compact':True,'href':'#how-it-works'},'useGlideLinks')
    assert got['destination'] == 584  # 572 + 100 scroll - 68 nav - 20 buffer
    assert got['focused'] and got['prevented'] and got['scope'] is None


@needs_node
def test_phone_start_over_lands_on_the_card_after_its_intro():
    got=exercise('components/landing/useActiveStep.ts',r'''
      let destination;
      global.window={innerHeight:844,matchMedia:query=>({matches:query==='(max-width: 760px)'||query==='(max-width: 900px)'})};
      global.getComputedStyle=()=>({top:'96px'});
      const root={scrollTop:400,getBoundingClientRect:()=>({top:0}),scrollTo(value){destination=value.top}};
      const story={closest:()=>root,getBoundingClientRect:()=>({top:100})};
      const stage={offsetHeight:500};
      const step={getBoundingClientRect:()=>({top:1000,height:200})};
      const glided=component(0,{story:{current:story},stage:{current:stage},steps:{current:[step]}});
      return {glided,destination};
    ''',export_name='glideToStep')
    assert got == {'glided':True,'destination':804}

