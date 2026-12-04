"""Page measurements must not run for nested chat scrolls or event bursts."""
from tests.node_ts import needs_node, run_ts

MODULE = "components/landing/pageScroll.ts"
HARNESS = r"""
const events=()=>({handlers:new Map(),
 addEventListener(type,fn){this.handlers.set(type,fn)},
 removeEventListener(type,fn){if(this.handlers.get(type)===fn)this.handlers.delete(type)},
 emit(type,target=this){this.handlers.get(type)?.({target})},
});
let next=0, reads=0;
const frames=new Map();
const win={...events(),requestAnimationFrame(fn){frames.set(++next,fn);return next},cancelAnimationFrame(id){frames.delete(id)}};
const page=events();
const doc={defaultView:win};
const element={ownerDocument:doc,closest:()=>page};
const stop=m.observePageScroll(element,()=>reads++);
const flush=()=>{const pending=[...frames.values()];frames.clear();pending.forEach(fn=>fn())};
"""


@needs_node
def test_nested_scrolls_do_not_trigger_story_layout_reads():
    result = run_ts(MODULE, HARNESS + """
      for(let i=0;i<100;i++)page.emit('scroll',{});
      flush();stop();return reads;
    """)
    assert result == 0


@needs_node
def test_page_scroll_and_resize_measure_only_once_per_frame():
    result = run_ts(MODULE, HARNESS + """
      for(let i=0;i<100;i++){page.emit('scroll');win.emit('resize')}
      const queued=frames.size;flush();stop();return {queued,reads};
    """)
    assert result == {"queued": 1, "reads": 1}


@needs_node
def test_leaving_the_section_cancels_pending_work():
    result = run_ts(MODULE, HARNESS + """
      page.emit('scroll');stop();flush();
      page.emit('scroll');win.emit('resize');flush();return {reads,queued:frames.size};
    """)
    assert result == {"reads": 0, "queued": 0}
