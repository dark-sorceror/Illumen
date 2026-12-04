"""Reader intent survives transcript growth, composer resizing and source review."""
from tests.node_ts import needs_node, run_ts

MOD = "components/landing/chatPlace.ts"


@needs_node
def test_following_end_tracks_the_current_bottom_when_content_or_input_height_changes():
    got = run_ts(MOD, """
      const c=new m.ChatScroll();
      return [
        c.resize({height:400,full:1200},null),
        c.resize({height:250,full:1200},null),
        c.resize({height:250,full:1500},null),
        c.resize({height:500,full:1500},null),
      ];
    """)
    assert got == [800, 950, 1250, 1000]


@needs_node
def test_smooth_scroll_intermediate_positions_do_not_discard_the_end_intent():
    got = run_ts(MOD, """
      const c=new m.ChatScroll(); c.toEnd();
      c.observe({top:300,height:300,full:1200},[{top:0,height:1200}]);
      const during=c.resize({height:250,full:1400},null);
      c.observe({top:1150,height:250,full:1400},[]);
      // A later unexpected backward scroll after settling counts as reading back.
      c.observe({top:300,height:250,full:1400},[{top:0,height:1400}]);
      return {during,following:c.followingEnd,canFollow:c.canFollow()};
    """)
    assert got == {"during": 1150, "following": False, "canFollow": False}


@needs_node
def test_reader_anchor_survives_width_and_height_changes_without_being_pulled_down():
    got = run_ts(MOD, """
      const c=new m.ChatScroll(); c.userInput();
      c.observe({top:150,height:250,full:1000},[{top:0,height:100},{top:120,height:200}]);
      const before=JSON.stringify(c.place);
      const rewrapped=c.resize({height:200,full:1400},{top:170,height:300});
      const newMessage=c.resize({height:180,full:1800},{top:170,height:300});
      return {rewrapped,newMessage,canFollow:c.canFollow(),same:before===JSON.stringify(c.place)};
    """)
    assert got == {"rewrapped": 215, "newMessage": 215, "canFollow": False, "same": True}


@needs_node
def test_scripted_seam_and_manual_reading_have_different_follow_permissions():
    got = run_ts(MOD, """
      const c=new m.ChatScroll();
      const view={top:120,height:250,full:1000}, blocks=[{top:0,height:100},{top:120,height:200}];
      c.elsewhere(true); c.observe(view,blocks);
      const automatic=c.canFollow();
      c.userInput(); c.observe(view,blocks);
      const manual=c.canFollow();
      c.observe({top:750,height:250,full:1000},blocks);
      const backAtEnd=c.canFollow();
      c.elsewhere(); c.observe(view,blocks);
      return {automatic,manual,backAtEnd,explicitInspection:c.canFollow()};
    """)
    assert got == {"automatic": True, "manual": False, "backAtEnd": True, "explicitInspection": False}


@needs_node
def test_summary_animation_leaves_the_end_without_becoming_a_manual_scroll():
    got = run_ts(MOD, """
      const blocks=[{top:0,height:500},{top:520,height:250}];
      return [true,false].map(automatic=>{
        const c=new m.ChatScroll(); c.elsewhere(automatic);
        // The first animation frame is still within the near-end threshold.
        c.observe({top:748,height:250,full:1000},blocks);
        const resize=c.resize({height:220,full:1000},null);
        c.observe({top:520,height:250,full:1000},blocks);
        return {resize,follow:c.canFollow()};
      });
    """)
    assert got == [{"resize": None, "follow": True}, {"resize": None, "follow": False}]
