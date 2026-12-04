"""Exercise the actual scrolling controller with live geometry and a fake RAF clock."""
from tests.node_ts import needs_node, run_ts

MOD = "components/landing/chatGlide.ts"
CLOCK = """
const make = (rounded=false) => {
  let top=0, max=900, time=0, visible=true, reduced=false, next=0, settled=0, peak=0;
  const frames=new Map(), writes=[];
  const glide=m.createChatGlide({
    top:()=>top, max:()=>max, visible:()=>visible, reduced:()=>reduced, now:()=>time,
    write:value=>{top=rounded?Math.min(max,Math.round(value)):value;writes.push(top)},
    frame:callback=>{frames.set(++next,callback);peak=Math.max(peak,frames.size);return next},
    cancel:id=>frames.delete(id), settled:()=>settled++,
  });
  const step=(ms=16)=>{time+=ms;const current=[...frames.values()];frames.clear();current.forEach(cb=>cb(time))};
  const drain=()=>{for(let i=0;i<300 && frames.size;i++)step()};
  return {glide,step,drain,frames,writes,get top(){return top},get max(){return max},
    set max(v){max=v},set visible(v){visible=v},set reduced(v){reduced=v},
    get settled(){return settled},get peak(){return peak}};
};
"""


@needs_node
def test_scroll_retargets_new_message_height_and_finishes_at_the_exact_bottom():
    got = run_ts(MOD, CLOCK + """
      const c=make(); c.glide.to(()=>c.max);
      for(let i=0;i<8;i++)c.step();
      const before=c.top; c.max=1400; c.drain();
      return {before,top:c.top,max:c.max,running:c.glide.running(),frames:c.frames.size,settled:c.settled};
    """)
    assert 0 < got["before"] < 900
    assert got["top"] == got["max"] == 1400
    assert got["running"] is False and got["frames"] == 0 and got["settled"] == 1


@needs_node
def test_input_resize_and_repeated_follow_requests_share_one_frame_loop():
    got = run_ts(MOD, CLOCK + """
      const c=make(); c.glide.to(()=>c.max);
      for(let i=0;i<6;i++){c.step();c.glide.to(()=>c.max)}
      c.max=620;c.glide.to(()=>c.max);c.drain();
      return {top:c.top,peak:c.peak,running:c.glide.running(),maxWrite:Math.max(...c.writes)};
    """)
    assert got["top"] == 620
    assert got["peak"] == 1 and got["running"] is False
    assert got["maxWrite"] <= 900


@needs_node
def test_rounded_scroll_positions_do_not_stall_short_of_the_end():
    got = run_ts(MOD, CLOCK + """
      const c=make(true);c.glide.to(()=>c.max);c.drain();
      return {top:c.top,frames:c.frames.size,running:c.glide.running()};
    """)
    assert got == {"top": 900, "frames": 0, "running": False}


@needs_node
def test_reader_cancellation_and_hidden_previews_stop_writing():
    got = run_ts(MOD, CLOCK + """
      const c=make();c.glide.to(()=>c.max);c.step();
      c.glide.stop();const atCancel=c.top;c.step();c.drain();
      const afterCancel=c.top;c.glide.to(()=>c.max);c.visible=false;c.step();
      return {atCancel,afterCancel,afterHidden:c.top,frames:c.frames.size,running:c.glide.running()};
    """)
    assert got["atCancel"] == got["afterCancel"] == got["afterHidden"]
    assert got["frames"] == 0 and got["running"] is False


@needs_node
def test_reduced_motion_reaches_the_end_without_an_animation():
    got = run_ts(MOD, CLOCK + """
      const c=make();c.reduced=true;c.glide.to(()=>c.max);
      return {top:c.top,frames:c.frames.size,settled:c.settled};
    """)
    assert got == {"top": 900, "frames": 0, "settled": 1}
