"""Exercise browser scroll events, observer delivery and Window method receivers.

The DOM is simulated; the real viewport wiring, intent policy and animation
controller run together. This covers failures that a fake animation clock alone
cannot detect, without claiming a real browser visual check.
"""
from tests.node_ts import needs_node, run_ts

MOD = "components/landing/chatViewport.ts"
DOM = r"""
const make = (reduced=false) => {
  let time=0, next=0, top=0, pendingScroll=false, inObserver=false, writes=0;
  const frames=new Map();
  const events=()=>({listeners:new Map(),
    addEventListener(type,fn){if(!this.listeners.has(type))this.listeners.set(type,new Set());this.listeners.get(type).add(fn)},
    removeEventListener(type,fn){this.listeners.get(type)?.delete(fn)},
    emit(type,event={}){for(const fn of [...(this.listeners.get(type)||[])])fn(event)},
  });
  const win={...events(),performance:{now:()=>time},matchMedia:()=>({matches:reduced}),
    requestAnimationFrame(fn){if(this!==win)throw new TypeError('Illegal Window invocation');frames.set(++next,fn);return next},
    cancelAnimationFrame(id){if(this!==win)throw new TypeError('Illegal Window invocation');frames.delete(id)},
  };
  let observer;
  globalThis.ResizeObserver=class {
    constructor(fn){this.fn=fn;observer=this} observe(){} disconnect(){this.off=true}
    notify(){if(!this.off){inObserver=true;try{this.fn()}finally{inObserver=false}}}
  };
  const scroller={...events(),ownerDocument:{defaultView:win},clientWidth:600,clientHeight:300,scrollHeight:1200,clientTop:0,
    getBoundingClientRect:()=>({top:100,right:600}),
    get scrollTop(){return top},set scrollTop(value){
      if(inObserver)throw Error('scroll write during observer delivery');
      writes++;const next=Math.max(0,Math.min(this.scrollHeight-this.clientHeight,value));
      if(next!==top){top=next;pendingScroll=true}
    },
  };
  const blocks=[{at:0,height:500},{at:520,height:680}];
  const messages=blocks.map(block=>({isConnected:true,getBoundingClientRect:()=>({top:100+block.at-top,height:block.height})}));
  scroller.firstElementChild={...events(),children:messages};
  const viewport=m.connectChatViewport(scroller);
  const flush=()=>{if(pendingScroll){pendingScroll=false;scroller.emit('scroll')}};
  const step=()=>{flush();time+=16;const current=[...frames.values()];frames.clear();for(const fn of current)fn(time);flush()};
  const drain=()=>{for(let i=0;i<300&&(frames.size||pendingScroll);i++)step();if(frames.size)throw Error('scroll never settles')};
  const resize=(full,height=scroller.clientHeight,width=scroller.clientWidth)=>{
    scroller.scrollHeight=full;scroller.clientHeight=height;scroller.clientWidth=width;
    // The browser can clamp and emit scroll before ResizeObserver runs.
    if(top>full-height){top=Math.max(0,full-height);pendingScroll=true}
    flush();observer.notify();
  };
  return {viewport,scroller,win,blocks,messages,frames,step,drain,resize,flush,
    notify:()=>observer.notify(),get writes(){return writes},get top(){return top}};
};
"""


@needs_node
def test_browser_cancel_methods_keep_the_window_receiver_for_input_and_cleanup():
    got = run_ts(MOD, DOM + """
      return ['wheel','keydown','pointerdown','touchmove','dispose'].map(kind=>{
        const c=make();c.viewport.toEnd();c.step();
        if(kind==='dispose')c.viewport.dispose();
        else c.scroller.emit(kind,{deltaY:-1,key:'ArrowUp',pointerType:'mouse',clientX:599,touches:[{clientY:10}]});
        const atCancel=c.top;c.drain();c.viewport.dispose();
        return {kind,stopped:c.top===atCancel,frames:c.frames.size};
      });
    """)
    assert all(row["stopped"] and row["frames"] == 0 for row in got)


@needs_node
def test_native_clamping_during_layout_does_not_disable_future_bottom_following():
    got = run_ts(MOD, DOM + """
      const c=make();c.viewport.toEnd();for(let i=0;i<7;i++)c.step();
      const partial=c.top;c.resize(600);c.step();c.resize(1800,240);c.drain();
      const first=c.top;c.resize(2200,280);c.drain();
      return {partial,first,last:c.top,frames:c.frames.size};
    """)
    assert got["partial"] > 300
    assert got["first"] == 1560 and got["last"] == 1920 and got["frames"] == 0


@needs_node
def test_settled_chat_follows_growth_and_composer_resizing_in_either_event_order():
    got = run_ts(MOD, DOM + """
      const c=make();c.viewport.toEnd();c.drain();
      const initial=c.top;c.resize(1700,210);c.notify();c.notify();c.drain();
      const grown=c.top;c.resize(800,400);c.drain();c.resize(1900,300);c.drain();
      return {initial,grown,last:c.top};
    """)
    assert got == {"initial": 900, "grown": 1490, "last": 1600}


@needs_node
def test_reader_scrolling_back_stays_on_the_same_message_when_content_rewraps():
    got = run_ts(MOD, DOM + """
      const c=make();c.viewport.toEnd();c.drain();
      c.scroller.emit('wheel',{deltaY:-100});c.scroller.scrollTop=600;c.flush();
      c.blocks[1].at=600;c.blocks[1].height=850;c.resize(1800,220,400);c.drain();
      const anchored=c.top;c.resize(2300);c.drain();
      return {anchored,last:c.top};
    """)
    assert abs(got["anchored"] - 700) == 0
    assert got["last"] == got["anchored"]


@needs_node
def test_summary_targets_use_scroller_coordinates_and_can_return_to_the_end():
    got = run_ts(MOD, DOM + """
      const c=make();c.viewport.toEnd();c.drain();
      c.viewport.toElement(c.messages[1],60,true);c.drain();const summary=c.top;
      c.viewport.toEnd();c.resize(1700);c.drain();
      return {summary,last:c.top};
    """)
    assert got == {"summary": 460, "last": 1400}


@needs_node
def test_hidden_preview_disposal_and_reduced_motion_leave_no_active_callbacks():
    got = run_ts(MOD, DOM + """
      const c=make();c.viewport.toEnd();c.step();c.resize(1200,300,0);c.drain();
      const hidden=c.top;c.resize(2000,300,600);c.drain();const shown=c.top;
      c.resize(2100);c.viewport.dispose();c.drain();
      const still=c.top;
      const r=make(true);r.viewport.toEnd();r.resize(1800,220);r.drain();
      return {hidden,shown,still,reduced:r.top,frames:c.frames.size};
    """)
    assert 0 < got["hidden"] < 900
    assert got["shown"] == got["still"] == 1700
    assert got["reduced"] == 1580 and got["frames"] == 0


@needs_node
def test_late_layout_scroll_does_not_disable_following_the_next_message():
    got = run_ts(MOD, DOM + """
      const c=make();c.viewport.toEnd();c.drain();
      // A browser adjustment can arrive after the layout has been observed.
      c.scroller.scrollTop=840;c.flush();c.drain();const corrected=c.top;
      c.resize(1800);c.drain();return {corrected,nextMessage:c.top};
    """)
    assert got == {"corrected":900,"nextMessage":1500}


@needs_node
def test_reading_up_during_growth_still_cancels_following_before_observer_delivery():
    got = run_ts(MOD, DOM + """
      const c=make();c.viewport.toEnd();c.drain();
      c.scroller.emit('wheel',{deltaY:-100});
      c.scroller.scrollHeight=1800;c.scroller.scrollTop=600;c.flush();
      c.notify();c.drain();const reading=c.top;
      c.resize(2200);c.drain();return {reading,later:c.top};
    """)
    assert got == {"reading":600,"later":600}


@needs_node
def test_downward_wheel_during_auto_follow_does_not_disable_it():
    got = run_ts(MOD, DOM + """
      const c=make();c.viewport.toEnd();c.step();
      c.scroller.emit('wheel',{deltaY:60});
      c.scroller.scrollTop=c.top+60;c.flush();c.drain();
      c.resize(1700);c.drain();return c.top;
    """)
    assert got == 1400


@needs_node
def test_scrollbar_drag_can_leave_the_bottom_again_without_another_pointerdown():
    got = run_ts(MOD, DOM + """
      const c=make();c.viewport.toEnd();c.drain();
      c.scroller.emit('pointerdown',{pointerType:'mouse',clientX:599});
      c.scroller.scrollTop=600;c.flush();
      c.scroller.scrollTop=900;c.flush();
      c.scroller.scrollTop=650;c.flush();c.drain();const dragged=c.top;
      c.win.emit('pointerup');c.resize(2000);c.drain();return {dragged,later:c.top};
    """)
    assert got == {"dragged":650,"later":650}


@needs_node
def test_final_animation_overflow_is_rechecked_without_a_resize_observer_notification():
    got = run_ts(MOD, DOM + """
      const c=make();c.viewport.toEnd();c.drain();
      c.scroller.scrollHeight=1350;
      c.scroller.firstElementChild.emit('animationend');c.drain();
      return {top:c.top,frames:c.frames.size};
    """)
    assert got == {"top":1050,"frames":0}


@needs_node
def test_new_message_growth_moves_through_intermediate_positions_and_settles_at_the_real_end():
    got = run_ts(MOD, DOM + """
      const c=make();c.viewport.toEnd();c.drain();
      c.resize(1900);c.step();c.step();const during=c.top;
      const positions=[c.top];c.resize(2300);
      for(let i=0;i<120;i++){c.step();positions.push(c.top)}
      c.drain();return {during,last:c.top,monotone:positions.every((v,i)=>i===0||v>=positions[i-1]),frames:c.frames.size};
    """)
    assert 900 < got['during'] < 1600
    assert got['last'] == 2000 and got['monotone'] and got['frames'] == 0
