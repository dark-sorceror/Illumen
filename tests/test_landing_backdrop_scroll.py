"""Backdrop release matches the real sticky card, including its native exit."""
from tests.node_ts import needs_node, run_ts

MODULE = 'components/landing/backdropScroll.ts'
HARNESS = r'''
const events=()=>({handlers:new Map(),
 addEventListener(type,fn){this.handlers.set(type,fn)},
 removeEventListener(type,fn){if(this.handlers.get(type)===fn)this.handlers.delete(type)},
 emit(type,target=this){this.handlers.get(type)?.({target})},
});
let storyBottom=1800, pinTop=237, stageHeight=494, position='sticky', next=0, reads=0;
const frames=new Map(), writes=[], anchors=[];
const sectionTop=()=>storyBottom-2200;
// Native sticky geometry: normal entry, viewport pin, then container-bound exit.
const stageTop=()=>Math.min(Math.max(pinTop,sectionTop()+132),storyBottom-stageHeight);
const win={...events(),innerHeight:900,
 getComputedStyle:()=>({position,top:`${pinTop}px`,getPropertyValue:()=> '48px'}),
 requestAnimationFrame(fn){frames.set(++next,fn);return next},
 cancelAnimationFrame(id){frames.delete(id)},
};
const nav={getBoundingClientRect:()=>({bottom:68})};
const page={...events(),getBoundingClientRect:()=>({top:0,bottom:win.innerHeight}),querySelector:()=>nav};
const doc={defaultView:win};
const stage={getBoundingClientRect(){reads++;return {top:stageTop(),height:stageHeight,left:120}}};
const openingTitle={offsetTop:29};
const aside={offsetTop:137,offsetParent:stage};
const stepTitle={offsetTop:58,offsetParent:aside};
const copy={};
const sectionProps={};
const section={ownerDocument:doc,closest:()=>page,
 style:{setProperty(key,value){sectionProps[key]=value}},
 querySelector(selector){return {'[data-story-stage]':stage,'#how-it-works-title':openingTitle,'[data-story-step-title]':stepTitle,'[data-story-copy]':copy}[selector]},
 getBoundingClientRect:()=>({top:sectionTop(),bottom:storyBottom+132})};
const dataset={},props={};
const backdrop={offsetHeight:832,
 dataset:new Proxy(dataset,{set(target,key,value){target[key]=value;writes.push(value);return true}}),
 style:{setProperty(key,value){props[key]=value;anchors.push(value)}},
};
const stop=m.observeStoryBackdrop(backdrop,section);
const flush=()=>{const pending=[...frames.values()];frames.clear();pending.forEach(fn=>fn())};
const scrollTo=(value)=>{storyBottom=value;page.emit('scroll');flush();return backdrop.dataset.released};
const fieldTop=()=>stageTop()+parseFloat(props['--backdrop-top']);
'''


@needs_node
def test_dots_enter_pin_and_exit_at_the_same_speed_as_the_card_without_scroll_callbacks():
    result = run_ts(MODULE, HARNESS + """
      const positions=[];
      for(const bottom of [3300,2800,1800,900,731,700,0,700,731,1800,3300]) {
        storyBottom=bottom;page.emit('scroll');
        positions.push({card:stageTop(),dots:fieldTop()});
      }
      const result={positions,scrollListener:page.handlers.has('scroll'),queued:frames.size};
      stop();return result;
    """)
    assert result['scrollListener'] is False and result['queued'] == 0
    assert all(row['dots'] - row['card'] == -169 for row in result['positions'])
    assert [row['dots'] for row in result['positions']] == [1063,563,68,68,68,37,-663,37,68,68,1063]


@needs_node
def test_resize_updates_the_offset_for_the_cards_new_pin():
    result = run_ts(MODULE, HARNESS + """
      const before=props['--backdrop-top'];
      win.innerHeight=700;pinTop=169;stageHeight=430;win.emit('resize');
      const after=props['--backdrop-top'];const left=props['--backdrop-left'];
      stop();return {before,after,left};
    """)
    assert result == {'before':'-169px','after':'-101px','left':'-120px'}


@needs_node
def test_scrolling_does_not_remeasure_or_write_the_background_and_cleanup_removes_resize_listener():
    result = run_ts(MODULE, HARNESS + """
      const initialReads=reads,initialWrites=anchors.length;
      for(let i=0;i<100;i++){storyBottom-=10;page.emit('scroll')}
      stop();win.emit('resize');flush();
      return {reads:reads-initialReads,writes:anchors.length-initialWrites,queued:frames.size,resize:win.handlers.has('resize')};
    """)
    assert result == {'reads':0,'writes':0,'queued':0,'resize':False}


@needs_node
def test_unpinned_short_windows_keep_the_field_in_normal_stage_flow():
    result = run_ts(MODULE, HARNESS + """
      position='relative';win.emit('resize');const top=props['--backdrop-top'];stop();return top;
    """)
    assert result == '0px'


@needs_node
def test_step_headline_matches_the_opening_headline_and_shares_its_dot_shift():
    result = run_ts(MODULE, HARNESS + """
      const shift=parseFloat(sectionProps['--story-copy-shift']);
      const openingTop=48+openingTitle.offsetTop;
      const laterTop=aside.offsetTop+stepTitle.offsetTop+shift;
      const initial={shift,openingTop,laterTop};
      // Repeated scroll measurements must not compound the applied shift.
      [850,700,500,0,900].forEach(scrollTo);
      const after=sectionProps['--story-copy-shift'];
      // A tighter layout changes the amount needed, preserving alignment.
      aside.offsetTop=105;win.emit('resize');flush();
      const resized=aside.offsetTop+stepTitle.offsetTop+parseFloat(sectionProps['--story-copy-shift']);
      stop();return {initial,after,resized};
    """)
    assert result == {'initial':{'shift':-118,'openingTop':77,'laterTop':77},'after':'-118px','resized':77}


@needs_node
def test_hidden_mobile_step_copy_does_not_raise_the_mobile_dot_pattern():
    result = run_ts(MODULE, HARNESS + """
      stepTitle.offsetParent=null;win.emit('resize');flush();
      const shift=sectionProps['--story-copy-shift'];stop();return shift;
    """)
    assert result == '0px'
