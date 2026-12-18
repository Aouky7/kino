// B5b harness: replay the host ApiConfig config-materialisation methods against one host JAR.
//
// ApiConfig is loaded from the side JAR passed on the command line, and that origin is
// proven before a single case runs.  Everything the two methods touch at run time is
// either a deterministic double compiled into the harness directory (Hawk, LOG, MD5,
// AdBlocker, DefaultConfig, IJKCode, ParseBean, LiveSettingGroup/Item, ProxyRule,
// OkGoHelper, VideoParseRuler, WebSniffRules, M3u8, SourceBean, SourceViewModel,
// Handler/Looper/TextUtils) or the pinned Gson from the library JAR; the frozen
// ApiConfig helpers the batch calls (`initLiveSettings`, `getLiveGroupIndex`,
// `addSuperParse`, `setDefaultParse`, `loadProxyRules`, `clearSpiderCache`) execute
// from the same side JAR, so both sides run identical code there.  Fixtures are frozen
// inside this file, so the reference and the candidate DEX are judged by the same
// contract, and the Python gate additionally requires every observation to be
// byte-identical between the two builds.  Nothing here runs Android, a network, a
// player, a plugin or the live-config loader.
import com.github.tvbox.osc.api.ApiConfig;
import com.github.tvbox.osc.bean.IJKCode;
import com.github.tvbox.osc.bean.LiveSettingGroup;
import com.github.tvbox.osc.bean.LiveSettingItem;
import com.github.tvbox.osc.bean.ParseBean;
import com.github.tvbox.osc.bean.ProxyRule;
import com.github.tvbox.osc.bean.SourceBean;
import com.github.tvbox.osc.util.AdBlocker;
import com.github.tvbox.osc.util.DefaultConfig;
import com.github.tvbox.osc.util.LOG;
import com.github.tvbox.osc.util.MD5;
import com.github.tvbox.osc.util.OkGoHelper;
import com.github.tvbox.osc.util.VideoParseRuler;
import com.github.tvbox.osc.util.WebSniffRules;
import com.github.tvbox.osc.viewmodel.SourceViewModel;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.orhanobut.hawk.Hawk;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public final class ApiConfigMaterializeHarness {
    private static final String EXPECTATIONS =
            "{\"loadDefaultConfig-ads-prefilled\": {\"firstAds\": [\"existing.example\"], \"firstLog\": [\"i:echo-default-config----" +
            "-------load\"], \"firstRun\": {\"codes\": [{\"name\": \"软解码\", \"options\": 14, \"selected\": false}, {\"name\": \"硬解码\", \"opti" +
            "ons\": 14, \"selected\": true}]}, \"secondAds\": [\"existing.example\"], \"secondLog\": [\"i:echo-default-config--------" +
            "---load\", \"i:echo-default-config-----------load\"], \"secondRun\": {\"codes\": [{\"name\": \"软解码\", \"options\": 14, \"sel" +
            "ected\": false}, {\"name\": \"硬解码\", \"options\": 14, \"selected\": true}]}}, \"loadDefaultConfig-codec-soft\": {\"firstAd" +
            "s\": [\"mimg.0c1q0l.cn\", \"www.googletagmanager.com\", \"www.google-analytics.com\", \"mc.usihnbcq.cn\", \"mg.g1mm3d.cn" +
            "\", \"mscs.svaeuzh.cn\", \"cnzz.hhttm.top\", \"tp.vinuxhome.com\", \"cnzz.mmstat.com\", \"www.baihuillq.com\", \"s23.cnzz." +
            "com\", \"z3.cnzz.com\", \"c.cnzz.com\", \"stj.v1vo.top\", \"z12.cnzz.com\", \"img.mosflower.cn\", \"tips.gamevvip.com\", \"e" +
            "hwe.yhdtns.com\", \"xdn.cqqc3.com\", \"www.jixunkyy.cn\", \"sp.chemacid.cn\", \"hm.baidu.com\", \"s9.cnzz.com\", \"z6.cnzz" +
            ".com\", \"um.cavuc.com\", \"mav.mavuz.com\", \"wofwk.aoidf3.com\", \"z5.cnzz.com\", \"xc.hubeijieshikj.cn\", \"tj.tianwenh" +
            "u.com\", \"xg.gars57.cn\", \"k.jinxiuzhilv.com\", \"cdn.bootcss.com\", \"ppl.xunzhuo123.com\", \"xomk.jiangjunmh.top\", \"" +
            "img.xunzhuo123.com\", \"z1.cnzz.com\", \"s13.cnzz.com\", \"xg.huataisangao.cn\", \"z7.cnzz.com\", \"xg.huataisangao.cn\"," +
            " \"z2.cnzz.com\", \"s96.cnzz.com\", \"q11.cnzz.com\", \"thy.dacedsfa.cn\", \"xg.whsbpw.cn\", \"s19.cnzz.com\", \"z8.cnzz.co" +
            "m\", \"s4.cnzz.com\", \"f5w.as12df.top\", \"ae01.alicdn.com\", \"www.92424.cn\", \"k.wudejia.com\", \"vivovip.mmszxc.top\"," +
            " \"qiu.xixiqiu.com\", \"cdnjs.hnfenxun.com\", \"cms.qdwght.com\"], \"firstLog\": [\"i:echo-default-config-----------loa" +
            "d\"], \"firstRun\": {\"codes\": [{\"name\": \"软解码\", \"options\": 14, \"selected\": true}, {\"name\": \"硬解码\", \"options\": 14, \"" +
            "selected\": false}]}, \"secondAds\": [\"mimg.0c1q0l.cn\", \"www.googletagmanager.com\", \"www.google-analytics.com\", \"" +
            "mc.usihnbcq.cn\", \"mg.g1mm3d.cn\", \"mscs.svaeuzh.cn\", \"cnzz.hhttm.top\", \"tp.vinuxhome.com\", \"cnzz.mmstat.com\", \"" +
            "www.baihuillq.com\", \"s23.cnzz.com\", \"z3.cnzz.com\", \"c.cnzz.com\", \"stj.v1vo.top\", \"z12.cnzz.com\", \"img.mosflowe" +
            "r.cn\", \"tips.gamevvip.com\", \"ehwe.yhdtns.com\", \"xdn.cqqc3.com\", \"www.jixunkyy.cn\", \"sp.chemacid.cn\", \"hm.baidu" +
            ".com\", \"s9.cnzz.com\", \"z6.cnzz.com\", \"um.cavuc.com\", \"mav.mavuz.com\", \"wofwk.aoidf3.com\", \"z5.cnzz.com\", \"xc.h" +
            "ubeijieshikj.cn\", \"tj.tianwenhu.com\", \"xg.gars57.cn\", \"k.jinxiuzhilv.com\", \"cdn.bootcss.com\", \"ppl.xunzhuo123." +
            "com\", \"xomk.jiangjunmh.top\", \"img.xunzhuo123.com\", \"z1.cnzz.com\", \"s13.cnzz.com\", \"xg.huataisangao.cn\", \"z7.cn" +
            "zz.com\", \"xg.huataisangao.cn\", \"z2.cnzz.com\", \"s96.cnzz.com\", \"q11.cnzz.com\", \"thy.dacedsfa.cn\", \"xg.whsbpw.cn" +
            "\", \"s19.cnzz.com\", \"z8.cnzz.com\", \"s4.cnzz.com\", \"f5w.as12df.top\", \"ae01.alicdn.com\", \"www.92424.cn\", \"k.wudej" +
            "ia.com\", \"vivovip.mmszxc.top\", \"qiu.xixiqiu.com\", \"cdnjs.hnfenxun.com\", \"cms.qdwght.com\"], \"secondLog\": [\"i:ec" +
            "ho-default-config-----------load\", \"i:echo-default-config-----------load\"], \"secondRun\": {\"codes\": [{\"name\": \"" +
            "软解码\", \"options\": 14, \"selected\": true}, {\"name\": \"硬解码\", \"options\": 14, \"selected\": false}]}}, \"loadDefaultConf" +
            "ig-fresh\": {\"firstAds\": [\"mimg.0c1q0l.cn\", \"www.googletagmanager.com\", \"www.google-analytics.com\", \"mc.usihnbc" +
            "q.cn\", \"mg.g1mm3d.cn\", \"mscs.svaeuzh.cn\", \"cnzz.hhttm.top\", \"tp.vinuxhome.com\", \"cnzz.mmstat.com\", \"www.baihui" +
            "llq.com\", \"s23.cnzz.com\", \"z3.cnzz.com\", \"c.cnzz.com\", \"stj.v1vo.top\", \"z12.cnzz.com\", \"img.mosflower.cn\", \"ti" +
            "ps.gamevvip.com\", \"ehwe.yhdtns.com\", \"xdn.cqqc3.com\", \"www.jixunkyy.cn\", \"sp.chemacid.cn\", \"hm.baidu.com\", \"s9" +
            ".cnzz.com\", \"z6.cnzz.com\", \"um.cavuc.com\", \"mav.mavuz.com\", \"wofwk.aoidf3.com\", \"z5.cnzz.com\", \"xc.hubeijieshi" +
            "kj.cn\", \"tj.tianwenhu.com\", \"xg.gars57.cn\", \"k.jinxiuzhilv.com\", \"cdn.bootcss.com\", \"ppl.xunzhuo123.com\", \"xom" +
            "k.jiangjunmh.top\", \"img.xunzhuo123.com\", \"z1.cnzz.com\", \"s13.cnzz.com\", \"xg.huataisangao.cn\", \"z7.cnzz.com\", \"" +
            "xg.huataisangao.cn\", \"z2.cnzz.com\", \"s96.cnzz.com\", \"q11.cnzz.com\", \"thy.dacedsfa.cn\", \"xg.whsbpw.cn\", \"s19.cn" +
            "zz.com\", \"z8.cnzz.com\", \"s4.cnzz.com\", \"f5w.as12df.top\", \"ae01.alicdn.com\", \"www.92424.cn\", \"k.wudejia.com\", \"" +
            "vivovip.mmszxc.top\", \"qiu.xixiqiu.com\", \"cdnjs.hnfenxun.com\", \"cms.qdwght.com\"], \"firstLog\": [\"i:echo-default-" +
            "config-----------load\"], \"firstRun\": {\"codes\": [{\"name\": \"软解码\", \"options\": 14, \"selected\": false}, {\"name\": \"硬" +
            "解码\", \"options\": 14, \"selected\": true}]}, \"secondAds\": [\"mimg.0c1q0l.cn\", \"www.googletagmanager.com\", \"www.goog" +
            "le-analytics.com\", \"mc.usihnbcq.cn\", \"mg.g1mm3d.cn\", \"mscs.svaeuzh.cn\", \"cnzz.hhttm.top\", \"tp.vinuxhome.com\", " +
            "\"cnzz.mmstat.com\", \"www.baihuillq.com\", \"s23.cnzz.com\", \"z3.cnzz.com\", \"c.cnzz.com\", \"stj.v1vo.top\", \"z12.cnzz" +
            ".com\", \"img.mosflower.cn\", \"tips.gamevvip.com\", \"ehwe.yhdtns.com\", \"xdn.cqqc3.com\", \"www.jixunkyy.cn\", \"sp.che" +
            "macid.cn\", \"hm.baidu.com\", \"s9.cnzz.com\", \"z6.cnzz.com\", \"um.cavuc.com\", \"mav.mavuz.com\", \"wofwk.aoidf3.com\", " +
            "\"z5.cnzz.com\", \"xc.hubeijieshikj.cn\", \"tj.tianwenhu.com\", \"xg.gars57.cn\", \"k.jinxiuzhilv.com\", \"cdn.bootcss.co" +
            "m\", \"ppl.xunzhuo123.com\", \"xomk.jiangjunmh.top\", \"img.xunzhuo123.com\", \"z1.cnzz.com\", \"s13.cnzz.com\", \"xg.huat" +
            "aisangao.cn\", \"z7.cnzz.com\", \"xg.huataisangao.cn\", \"z2.cnzz.com\", \"s96.cnzz.com\", \"q11.cnzz.com\", \"thy.dacedsf" +
            "a.cn\", \"xg.whsbpw.cn\", \"s19.cnzz.com\", \"z8.cnzz.com\", \"s4.cnzz.com\", \"f5w.as12df.top\", \"ae01.alicdn.com\", \"www" +
            ".92424.cn\", \"k.wudejia.com\", \"vivovip.mmszxc.top\", \"qiu.xixiqiu.com\", \"cdnjs.hnfenxun.com\", \"cms.qdwght.com\"]," +
            " \"secondLog\": [\"i:echo-default-config-----------load\", \"i:echo-default-config-----------load\"], \"secondRun\": {" +
            "\"codes\": [{\"name\": \"软解码\", \"options\": 14, \"selected\": false}, {\"name\": \"硬解码\", \"options\": 14, \"selected\": true}]" +
            "}}, \"parseJson-ads\": {\"ads\": [\"mimg.0c1q0l.cn\", \"www.googletagmanager.com\", \"www.google-analytics.com\", \"mc.us" +
            "ihnbcq.cn\", \"mg.g1mm3d.cn\", \"mscs.svaeuzh.cn\", \"cnzz.hhttm.top\", \"tp.vinuxhome.com\", \"cnzz.mmstat.com\", \"www.b" +
            "aihuillq.com\", \"s23.cnzz.com\", \"z3.cnzz.com\", \"c.cnzz.com\", \"stj.v1vo.top\", \"z12.cnzz.com\", \"img.mosflower.cn\"" +
            ", \"tips.gamevvip.com\", \"ehwe.yhdtns.com\", \"xdn.cqqc3.com\", \"www.jixunkyy.cn\", \"sp.chemacid.cn\", \"hm.baidu.com\"" +
            ", \"s9.cnzz.com\", \"z6.cnzz.com\", \"um.cavuc.com\", \"mav.mavuz.com\", \"wofwk.aoidf3.com\", \"z5.cnzz.com\", \"xc.hubeij" +
            "ieshikj.cn\", \"tj.tianwenhu.com\", \"xg.gars57.cn\", \"k.jinxiuzhilv.com\", \"cdn.bootcss.com\", \"ppl.xunzhuo123.com\"," +
            " \"xomk.jiangjunmh.top\", \"img.xunzhuo123.com\", \"z1.cnzz.com\", \"s13.cnzz.com\", \"xg.huataisangao.cn\", \"z7.cnzz.co" +
            "m\", \"xg.huataisangao.cn\", \"z2.cnzz.com\", \"s96.cnzz.com\", \"q11.cnzz.com\", \"thy.dacedsfa.cn\", \"xg.whsbpw.cn\", \"s" +
            "19.cnzz.com\", \"z8.cnzz.com\", \"s4.cnzz.com\", \"f5w.as12df.top\", \"ae01.alicdn.com\", \"www.92424.cn\", \"k.wudejia.co" +
            "m\", \"vivovip.mmszxc.top\", \"qiu.xixiqiu.com\", \"cdnjs.hnfenxun.com\", \"cms.qdwght.com\", \"ad1.example\", \"ad2.examp" +
            "le\"], \"defaultConfigCalls\": [\"safeJsonString:spider\", \"safeJsonString:jarCache\", \"safeJsonString:danmaku\", \"sa" +
            "feJsonString:wallpaper\", \"safeJsonString:logo\", \"safeJsonInt:searchable\", \"safeJsonInt:quickSearch\", \"safeJson" +
            "Int:push\", \"safeJsonInt:indexs\", \"safeJsonInt:changeable\", \"safeJsonInt:filterable\", \"safeJsonString:playUrl\"," +
            " \"safeJsonString:ext\", \"safeJsonString:jar\", \"safeJsonInt:playerType\", \"safeJsonStringList:categories\", \"safeJ" +
            "sonInt:timeout\", \"safeJsonString:click\", \"safeJsonString:style\", \"safeJsonString:category\", \"safeJsonString:ge" +
            "nre\", \"safeJsonInt:hide\", \"safeJsonString:header\", \"safeJsonStringList:flags\"], \"hawkCalls\": [\"put:live_group_" +
            "list\", \"get:home_api\", \"put:home_api\", \"get:api_url\", \"get:live_api_url\", \"get:live_api_history\", \"put:doh_jso" +
            "n\"], \"hawkStore\": {\"doh_json\": \"\", \"home_api\": \"a\", \"live_group_list\": \"[]\"}, \"logCalls\": [\"i:echo-load-config" +
            "_live\", \"i:echo-api-config-----------load\"], \"okGoCalls\": [\"setProxyList:null\", \"setDnsList\"], \"proxyRuleCalls" +
            "\": [], \"rulerCalls\": [], \"state\": {\"configLivesIsNull\": true, \"danmaku\": \"\", \"defaultParse\": null, \"homeKey\": " +
            "\"a\", \"jarCache\": \"true\", \"liveGroupRows\": [[], [\"默认\", \"16:9\", \"4:3\", \"填充\", \"原始\", \"裁剪\"], [\"ijk硬解\", \"ijk软解\", \"ex" +
            "o\"], [\"5s\", \"10s\", \"15s\", \"20s\", \"25s\", \"30s\"], [\"显示时间\", \"显示网速\", \"换台反转\", \"跨选分类\"], [], []], \"liveGroups\": 7, \"l" +
            "ogo\": \"\", \"myHosts\": {}, \"parseBeans\": [], \"sourceBeans\": [{\"api\": \"http://a\", \"categories\": [], \"category\": \"" +
            "\", \"changeable\": 1, \"click\": \"\", \"ext\": \"\", \"filterable\": 1, \"genre\": \"\", \"header\": \"\", \"hide\": 0, \"indexs\": 0" +
            ", \"jar\": \"\", \"key\": \"a\", \"name\": \"a\", \"playerType\": -1, \"playerUrl\": \"\", \"push\": 0, \"quickSearch\": 1, \"searcha" +
            "ble\": 1, \"style\": \"\", \"timeout\": 0, \"type\": 3}], \"sourceKeys\": [\"a\"], \"spider\": \"\", \"vipParseFlags\": [], \"wall" +
            "paper\": \"\"}, \"webSniffCalls\": [\"load:null:2\"]}, \"parseJson-doh\": {\"ads\": [\"mimg.0c1q0l.cn\", \"www.googletagmana" +
            "ger.com\", \"www.google-analytics.com\", \"mc.usihnbcq.cn\", \"mg.g1mm3d.cn\", \"mscs.svaeuzh.cn\", \"cnzz.hhttm.top\", \"" +
            "tp.vinuxhome.com\", \"cnzz.mmstat.com\", \"www.baihuillq.com\", \"s23.cnzz.com\", \"z3.cnzz.com\", \"c.cnzz.com\", \"stj.v" +
            "1vo.top\", \"z12.cnzz.com\", \"img.mosflower.cn\", \"tips.gamevvip.com\", \"ehwe.yhdtns.com\", \"xdn.cqqc3.com\", \"www.ji" +
            "xunkyy.cn\", \"sp.chemacid.cn\", \"hm.baidu.com\", \"s9.cnzz.com\", \"z6.cnzz.com\", \"um.cavuc.com\", \"mav.mavuz.com\", \"" +
            "wofwk.aoidf3.com\", \"z5.cnzz.com\", \"xc.hubeijieshikj.cn\", \"tj.tianwenhu.com\", \"xg.gars57.cn\", \"k.jinxiuzhilv.co" +
            "m\", \"cdn.bootcss.com\", \"ppl.xunzhuo123.com\", \"xomk.jiangjunmh.top\", \"img.xunzhuo123.com\", \"z1.cnzz.com\", \"s13." +
            "cnzz.com\", \"xg.huataisangao.cn\", \"z7.cnzz.com\", \"xg.huataisangao.cn\", \"z2.cnzz.com\", \"s96.cnzz.com\", \"q11.cnzz" +
            ".com\", \"thy.dacedsfa.cn\", \"xg.whsbpw.cn\", \"s19.cnzz.com\", \"z8.cnzz.com\", \"s4.cnzz.com\", \"f5w.as12df.top\", \"ae0" +
            "1.alicdn.com\", \"www.92424.cn\", \"k.wudejia.com\", \"vivovip.mmszxc.top\", \"qiu.xixiqiu.com\", \"cdnjs.hnfenxun.com\"," +
            " \"cms.qdwght.com\"], \"defaultConfigCalls\": [\"safeJsonString:spider\", \"safeJsonString:jarCache\", \"safeJsonString" +
            ":danmaku\", \"safeJsonString:wallpaper\", \"safeJsonString:logo\", \"safeJsonInt:searchable\", \"safeJsonInt:quickSear" +
            "ch\", \"safeJsonInt:push\", \"safeJsonInt:indexs\", \"safeJsonInt:changeable\", \"safeJsonInt:filterable\", \"safeJsonSt" +
            "ring:playUrl\", \"safeJsonString:ext\", \"safeJsonString:jar\", \"safeJsonInt:playerType\", \"safeJsonStringList:categ" +
            "ories\", \"safeJsonInt:timeout\", \"safeJsonString:click\", \"safeJsonString:style\", \"safeJsonString:category\", \"saf" +
            "eJsonString:genre\", \"safeJsonInt:hide\", \"safeJsonString:header\", \"safeJsonStringList:flags\"], \"hawkCalls\": [\"p" +
            "ut:live_group_list\", \"get:home_api\", \"put:home_api\", \"get:api_url\", \"get:live_api_url\", \"get:live_api_history\"" +
            ", \"get:doh_json\", \"put:doh_url\", \"put:doh_json\"], \"hawkStore\": {\"doh_json\": \"[\\\"https://dns.example/q\\\"]\", \"do" +
            "h_url\": \"0\", \"home_api\": \"a\", \"live_group_list\": \"[]\"}, \"logCalls\": [\"i:echo-load-config_live\", \"i:echo-api-co" +
            "nfig-----------load\"], \"okGoCalls\": [\"setProxyList:null\", \"setDnsList\"], \"proxyRuleCalls\": [], \"rulerCalls\": [" +
            "], \"state\": {\"configLivesIsNull\": true, \"danmaku\": \"\", \"defaultParse\": null, \"homeKey\": \"a\", \"jarCache\": \"true" +
            "\", \"liveGroupRows\": [[], [\"默认\", \"16:9\", \"4:3\", \"填充\", \"原始\", \"裁剪\"], [\"ijk硬解\", \"ijk软解\", \"exo\"], [\"5s\", \"10s\", \"15" +
            "s\", \"20s\", \"25s\", \"30s\"], [\"显示时间\", \"显示网速\", \"换台反转\", \"跨选分类\"], [], []], \"liveGroups\": 7, \"logo\": \"\", \"myHosts\": {" +
            "}, \"parseBeans\": [], \"sourceBeans\": [{\"api\": \"http://a\", \"categories\": [], \"category\": \"\", \"changeable\": 1, \"c" +
            "lick\": \"\", \"ext\": \"\", \"filterable\": 1, \"genre\": \"\", \"header\": \"\", \"hide\": 0, \"indexs\": 0, \"jar\": \"\", \"key\": \"a" +
            "\", \"name\": \"a\", \"playerType\": -1, \"playerUrl\": \"\", \"push\": 0, \"quickSearch\": 1, \"searchable\": 1, \"style\": \"\", " +
            "\"timeout\": 0, \"type\": 3}], \"sourceKeys\": [\"a\"], \"spider\": \"\", \"vipParseFlags\": [], \"wallpaper\": \"\"}, \"webSniff" +
            "Calls\": [\"load:null:null\"]}, \"parseJson-doh-same\": {\"ads\": [\"mimg.0c1q0l.cn\", \"www.googletagmanager.com\", \"www" +
            ".google-analytics.com\", \"mc.usihnbcq.cn\", \"mg.g1mm3d.cn\", \"mscs.svaeuzh.cn\", \"cnzz.hhttm.top\", \"tp.vinuxhome.c" +
            "om\", \"cnzz.mmstat.com\", \"www.baihuillq.com\", \"s23.cnzz.com\", \"z3.cnzz.com\", \"c.cnzz.com\", \"stj.v1vo.top\", \"z12" +
            ".cnzz.com\", \"img.mosflower.cn\", \"tips.gamevvip.com\", \"ehwe.yhdtns.com\", \"xdn.cqqc3.com\", \"www.jixunkyy.cn\", \"s" +
            "p.chemacid.cn\", \"hm.baidu.com\", \"s9.cnzz.com\", \"z6.cnzz.com\", \"um.cavuc.com\", \"mav.mavuz.com\", \"wofwk.aoidf3.c" +
            "om\", \"z5.cnzz.com\", \"xc.hubeijieshikj.cn\", \"tj.tianwenhu.com\", \"xg.gars57.cn\", \"k.jinxiuzhilv.com\", \"cdn.bootc" +
            "ss.com\", \"ppl.xunzhuo123.com\", \"xomk.jiangjunmh.top\", \"img.xunzhuo123.com\", \"z1.cnzz.com\", \"s13.cnzz.com\", \"xg" +
            ".huataisangao.cn\", \"z7.cnzz.com\", \"xg.huataisangao.cn\", \"z2.cnzz.com\", \"s96.cnzz.com\", \"q11.cnzz.com\", \"thy.da" +
            "cedsfa.cn\", \"xg.whsbpw.cn\", \"s19.cnzz.com\", \"z8.cnzz.com\", \"s4.cnzz.com\", \"f5w.as12df.top\", \"ae01.alicdn.com\"," +
            " \"www.92424.cn\", \"k.wudejia.com\", \"vivovip.mmszxc.top\", \"qiu.xixiqiu.com\", \"cdnjs.hnfenxun.com\", \"cms.qdwght.c" +
            "om\"], \"defaultConfigCalls\": [\"safeJsonString:spider\", \"safeJsonString:jarCache\", \"safeJsonString:danmaku\", \"sa" +
            "feJsonString:wallpaper\", \"safeJsonString:logo\", \"safeJsonInt:searchable\", \"safeJsonInt:quickSearch\", \"safeJson" +
            "Int:push\", \"safeJsonInt:indexs\", \"safeJsonInt:changeable\", \"safeJsonInt:filterable\", \"safeJsonString:playUrl\"," +
            " \"safeJsonString:ext\", \"safeJsonString:jar\", \"safeJsonInt:playerType\", \"safeJsonStringList:categories\", \"safeJ" +
            "sonInt:timeout\", \"safeJsonString:click\", \"safeJsonString:style\", \"safeJsonString:category\", \"safeJsonString:ge" +
            "nre\", \"safeJsonInt:hide\", \"safeJsonString:header\", \"safeJsonStringList:flags\"], \"hawkCalls\": [\"put:live_group_" +
            "list\", \"get:home_api\", \"put:home_api\", \"get:api_url\", \"get:live_api_url\", \"get:live_api_history\", \"get:doh_jso" +
            "n\"], \"hawkStore\": {\"doh_json\": \"[\\\"https://dns.example/q\\\"]\", \"home_api\": \"a\", \"live_group_list\": \"[]\"}, \"logC" +
            "alls\": [\"i:echo-load-config_live\", \"i:echo-api-config-----------load\"], \"okGoCalls\": [\"setProxyList:null\", \"se" +
            "tDnsList\"], \"proxyRuleCalls\": [], \"rulerCalls\": [], \"state\": {\"configLivesIsNull\": true, \"danmaku\": \"\", \"defau" +
            "ltParse\": null, \"homeKey\": \"a\", \"jarCache\": \"true\", \"liveGroupRows\": [[], [\"默认\", \"16:9\", \"4:3\", \"填充\", \"原始\", \"裁" +
            "剪\"], [\"ijk硬解\", \"ijk软解\", \"exo\"], [\"5s\", \"10s\", \"15s\", \"20s\", \"25s\", \"30s\"], [\"显示时间\", \"显示网速\", \"换台反转\", \"跨选分类\"], [" +
            "], []], \"liveGroups\": 7, \"logo\": \"\", \"myHosts\": {}, \"parseBeans\": [], \"sourceBeans\": [{\"api\": \"http://a\", \"cat" +
            "egories\": [], \"category\": \"\", \"changeable\": 1, \"click\": \"\", \"ext\": \"\", \"filterable\": 1, \"genre\": \"\", \"header\":" +
            " \"\", \"hide\": 0, \"indexs\": 0, \"jar\": \"\", \"key\": \"a\", \"name\": \"a\", \"playerType\": -1, \"playerUrl\": \"\", \"push\": 0," +
            " \"quickSearch\": 1, \"searchable\": 1, \"style\": \"\", \"timeout\": 0, \"type\": 3}], \"sourceKeys\": [\"a\"], \"spider\": \"\"," +
            " \"vipParseFlags\": [], \"wallpaper\": \"\"}, \"webSniffCalls\": [\"load:null:null\"]}, \"parseJson-full\": {\"ads\": [\"mimg" +
            ".0c1q0l.cn\", \"www.googletagmanager.com\", \"www.google-analytics.com\", \"mc.usihnbcq.cn\", \"mg.g1mm3d.cn\", \"mscs.s" +
            "vaeuzh.cn\", \"cnzz.hhttm.top\", \"tp.vinuxhome.com\", \"cnzz.mmstat.com\", \"www.baihuillq.com\", \"s23.cnzz.com\", \"z3." +
            "cnzz.com\", \"c.cnzz.com\", \"stj.v1vo.top\", \"z12.cnzz.com\", \"img.mosflower.cn\", \"tips.gamevvip.com\", \"ehwe.yhdtns" +
            ".com\", \"xdn.cqqc3.com\", \"www.jixunkyy.cn\", \"sp.chemacid.cn\", \"hm.baidu.com\", \"s9.cnzz.com\", \"z6.cnzz.com\", \"um" +
            ".cavuc.com\", \"mav.mavuz.com\", \"wofwk.aoidf3.com\", \"z5.cnzz.com\", \"xc.hubeijieshikj.cn\", \"tj.tianwenhu.com\", \"x" +
            "g.gars57.cn\", \"k.jinxiuzhilv.com\", \"cdn.bootcss.com\", \"ppl.xunzhuo123.com\", \"xomk.jiangjunmh.top\", \"img.xunzhu" +
            "o123.com\", \"z1.cnzz.com\", \"s13.cnzz.com\", \"xg.huataisangao.cn\", \"z7.cnzz.com\", \"xg.huataisangao.cn\", \"z2.cnzz." +
            "com\", \"s96.cnzz.com\", \"q11.cnzz.com\", \"thy.dacedsfa.cn\", \"xg.whsbpw.cn\", \"s19.cnzz.com\", \"z8.cnzz.com\", \"s4.cn" +
            "zz.com\", \"f5w.as12df.top\", \"ae01.alicdn.com\", \"www.92424.cn\", \"k.wudejia.com\", \"vivovip.mmszxc.top\", \"qiu.xixi" +
            "qiu.com\", \"cdnjs.hnfenxun.com\", \"cms.qdwght.com\"], \"defaultConfigCalls\": [\"safeJsonString:spider\", \"safeJsonSt" +
            "ring:jarCache\", \"safeJsonString:danmaku\", \"safeJsonString:wallpaper\", \"safeJsonString:logo\", \"safeJsonInt:sear" +
            "chable\", \"safeJsonInt:quickSearch\", \"safeJsonInt:push\", \"safeJsonInt:indexs\", \"safeJsonInt:changeable\", \"safeJ" +
            "sonInt:filterable\", \"safeJsonString:playUrl\", \"safeJsonString:ext\", \"safeJsonString:jar\", \"safeJsonInt:playerT" +
            "ype\", \"safeJsonStringList:categories\", \"safeJsonInt:timeout\", \"safeJsonString:click\", \"safeJsonString:style\", " +
            "\"safeJsonString:category\", \"safeJsonString:genre\", \"safeJsonInt:hide\", \"safeJsonString:header\", \"safeJsonStrin" +
            "gList:flags\"], \"hawkCalls\": [\"put:live_group_list\", \"get:home_api\", \"put:home_api\", \"get:api_url\", \"get:live_a" +
            "pi_url\", \"get:live_api_history\", \"put:doh_json\"], \"hawkStore\": {\"doh_json\": \"\", \"home_api\": \"a\", \"live_group_l" +
            "ist\": \"[]\"}, \"logCalls\": [\"i:echo-load-config_live\", \"i:echo-api-config-----------load\"], \"okGoCalls\": [\"setPr" +
            "oxyList:null\", \"setDnsList\"], \"proxyRuleCalls\": [], \"rulerCalls\": [], \"state\": {\"configLivesIsNull\": true, \"da" +
            "nmaku\": \"dm\", \"defaultParse\": null, \"homeKey\": \"a\", \"jarCache\": \"false\", \"liveGroupRows\": [[], [\"默认\", \"16:9\", " +
            "\"4:3\", \"填充\", \"原始\", \"裁剪\"], [\"ijk硬解\", \"ijk软解\", \"exo\"], [\"5s\", \"10s\", \"15s\", \"20s\", \"25s\", \"30s\"], [\"显示时间\", \"显示网速" +
            "\", \"换台反转\", \"跨选分类\"], [], []], \"liveGroups\": 7, \"logo\": \"lg\", \"myHosts\": {}, \"parseBeans\": [], \"sourceBeans\": [{" +
            "\"api\": \"http://a\", \"categories\": [\"c1\", \"c2\"], \"category\": \"cat\", \"changeable\": 0, \"click\": \"clk\", \"ext\": \"ext" +
            "\", \"filterable\": 0, \"genre\": \"gn\", \"header\": \"hdr\", \"hide\": 1, \"indexs\": 4, \"jar\": \"jar\", \"key\": \"a\", \"name\": " +
            "\"A\", \"playerType\": 1, \"playerUrl\": \"pu\", \"push\": 2, \"quickSearch\": 0, \"searchable\": 0, \"style\": \"st\", \"timeout" +
            "\": 30, \"type\": 3}], \"sourceKeys\": [\"a\"], \"spider\": \"sp\", \"vipParseFlags\": [\"flag1\", \"flag2\"], \"wallpaper\": \"wp" +
            "\"}, \"webSniffCalls\": [\"load:null:null\"]}, \"parseJson-home-hide\": {\"ads\": [\"mimg.0c1q0l.cn\", \"www.googletagmana" +
            "ger.com\", \"www.google-analytics.com\", \"mc.usihnbcq.cn\", \"mg.g1mm3d.cn\", \"mscs.svaeuzh.cn\", \"cnzz.hhttm.top\", \"" +
            "tp.vinuxhome.com\", \"cnzz.mmstat.com\", \"www.baihuillq.com\", \"s23.cnzz.com\", \"z3.cnzz.com\", \"c.cnzz.com\", \"stj.v" +
            "1vo.top\", \"z12.cnzz.com\", \"img.mosflower.cn\", \"tips.gamevvip.com\", \"ehwe.yhdtns.com\", \"xdn.cqqc3.com\", \"www.ji" +
            "xunkyy.cn\", \"sp.chemacid.cn\", \"hm.baidu.com\", \"s9.cnzz.com\", \"z6.cnzz.com\", \"um.cavuc.com\", \"mav.mavuz.com\", \"" +
            "wofwk.aoidf3.com\", \"z5.cnzz.com\", \"xc.hubeijieshikj.cn\", \"tj.tianwenhu.com\", \"xg.gars57.cn\", \"k.jinxiuzhilv.co" +
            "m\", \"cdn.bootcss.com\", \"ppl.xunzhuo123.com\", \"xomk.jiangjunmh.top\", \"img.xunzhuo123.com\", \"z1.cnzz.com\", \"s13." +
            "cnzz.com\", \"xg.huataisangao.cn\", \"z7.cnzz.com\", \"xg.huataisangao.cn\", \"z2.cnzz.com\", \"s96.cnzz.com\", \"q11.cnzz" +
            ".com\", \"thy.dacedsfa.cn\", \"xg.whsbpw.cn\", \"s19.cnzz.com\", \"z8.cnzz.com\", \"s4.cnzz.com\", \"f5w.as12df.top\", \"ae0" +
            "1.alicdn.com\", \"www.92424.cn\", \"k.wudejia.com\", \"vivovip.mmszxc.top\", \"qiu.xixiqiu.com\", \"cdnjs.hnfenxun.com\"," +
            " \"cms.qdwght.com\"], \"defaultConfigCalls\": [\"safeJsonString:spider\", \"safeJsonString:jarCache\", \"safeJsonString" +
            ":danmaku\", \"safeJsonString:wallpaper\", \"safeJsonString:logo\", \"safeJsonInt:searchable\", \"safeJsonInt:quickSear" +
            "ch\", \"safeJsonInt:push\", \"safeJsonInt:indexs\", \"safeJsonInt:changeable\", \"safeJsonInt:filterable\", \"safeJsonSt" +
            "ring:playUrl\", \"safeJsonString:ext\", \"safeJsonString:jar\", \"safeJsonInt:playerType\", \"safeJsonStringList:categ" +
            "ories\", \"safeJsonInt:timeout\", \"safeJsonString:click\", \"safeJsonString:style\", \"safeJsonString:category\", \"saf" +
            "eJsonString:genre\", \"safeJsonInt:hide\", \"safeJsonString:header\", \"safeJsonInt:searchable\", \"safeJsonInt:quickS" +
            "earch\", \"safeJsonInt:push\", \"safeJsonInt:indexs\", \"safeJsonInt:changeable\", \"safeJsonInt:filterable\", \"safeJso" +
            "nString:playUrl\", \"safeJsonString:ext\", \"safeJsonString:jar\", \"safeJsonInt:playerType\", \"safeJsonStringList:ca" +
            "tegories\", \"safeJsonInt:timeout\", \"safeJsonString:click\", \"safeJsonString:style\", \"safeJsonString:category\", \"" +
            "safeJsonString:genre\", \"safeJsonInt:hide\", \"safeJsonString:header\", \"safeJsonInt:searchable\", \"safeJsonInt:qui" +
            "ckSearch\", \"safeJsonInt:push\", \"safeJsonInt:indexs\", \"safeJsonInt:changeable\", \"safeJsonInt:filterable\", \"safe" +
            "JsonString:playUrl\", \"safeJsonString:ext\", \"safeJsonString:jar\", \"safeJsonInt:playerType\", \"safeJsonStringList" +
            ":categories\", \"safeJsonInt:timeout\", \"safeJsonString:click\", \"safeJsonString:style\", \"safeJsonString:category\"" +
            ", \"safeJsonString:genre\", \"safeJsonInt:hide\", \"safeJsonString:header\", \"safeJsonStringList:flags\"], \"hawkCalls" +
            "\": [\"put:live_group_list\", \"get:home_api\", \"put:home_api\", \"get:api_url\", \"get:live_api_url\", \"get:live_api_hi" +
            "story\", \"put:doh_json\"], \"hawkStore\": {\"doh_json\": \"\", \"home_api\": \"second\", \"live_group_list\": \"[]\"}, \"logCal" +
            "ls\": [\"i:echo-load-config_live\", \"i:echo-api-config-----------load\"], \"okGoCalls\": [\"setProxyList:null\", \"setD" +
            "nsList\"], \"proxyRuleCalls\": [], \"rulerCalls\": [], \"state\": {\"configLivesIsNull\": true, \"danmaku\": \"\", \"default" +
            "Parse\": null, \"homeKey\": \"second\", \"jarCache\": \"true\", \"liveGroupRows\": [[], [\"默认\", \"16:9\", \"4:3\", \"填充\", \"原始\"," +
            " \"裁剪\"], [\"ijk硬解\", \"ijk软解\", \"exo\"], [\"5s\", \"10s\", \"15s\", \"20s\", \"25s\", \"30s\"], [\"显示时间\", \"显示网速\", \"换台反转\", \"跨选分类\"]" +
            ", [], []], \"liveGroups\": 7, \"logo\": \"\", \"myHosts\": {}, \"parseBeans\": [], \"sourceBeans\": [{\"api\": \"http://f\", \"" +
            "categories\": [], \"category\": \"\", \"changeable\": 1, \"click\": \"\", \"ext\": \"\", \"filterable\": 1, \"genre\": \"\", \"heade" +
            "r\": \"\", \"hide\": 1, \"indexs\": 0, \"jar\": \"\", \"key\": \"first\", \"name\": \"F\", \"playerType\": -1, \"playerUrl\": \"\", \"pu" +
            "sh\": 0, \"quickSearch\": 1, \"searchable\": 1, \"style\": \"\", \"timeout\": 0, \"type\": 3}, {\"api\": \"http://s\", \"categor" +
            "ies\": [], \"category\": \"\", \"changeable\": 1, \"click\": \"\", \"ext\": \"\", \"filterable\": 1, \"genre\": \"\", \"header\": \"\"," +
            " \"hide\": 0, \"indexs\": 0, \"jar\": \"\", \"key\": \"second\", \"name\": \"S\", \"playerType\": -1, \"playerUrl\": \"\", \"push\": 0" +
            ", \"quickSearch\": 1, \"searchable\": 1, \"style\": \"\", \"timeout\": 0, \"type\": 3}, {\"api\": \"http://t\", \"categories\": " +
            "[], \"category\": \"\", \"changeable\": 1, \"click\": \"\", \"ext\": \"\", \"filterable\": 1, \"genre\": \"\", \"header\": \"\", \"hide" +
            "\": 1, \"indexs\": 0, \"jar\": \"\", \"key\": \"third\", \"name\": \"T\", \"playerType\": -1, \"playerUrl\": \"\", \"push\": 0, \"quic" +
            "kSearch\": 1, \"searchable\": 1, \"style\": \"\", \"timeout\": 0, \"type\": 3}], \"sourceKeys\": [\"first\", \"second\", \"third" +
            "\"], \"spider\": \"\", \"vipParseFlags\": [], \"wallpaper\": \"\"}, \"webSniffCalls\": [\"load:null:null\"]}, \"parseJson-host" +
            "-api\": {\"ads\": [\"mimg.0c1q0l.cn\", \"www.googletagmanager.com\", \"www.google-analytics.com\", \"mc.usihnbcq.cn\", \"m" +
            "g.g1mm3d.cn\", \"mscs.svaeuzh.cn\", \"cnzz.hhttm.top\", \"tp.vinuxhome.com\", \"cnzz.mmstat.com\", \"www.baihuillq.com\"," +
            " \"s23.cnzz.com\", \"z3.cnzz.com\", \"c.cnzz.com\", \"stj.v1vo.top\", \"z12.cnzz.com\", \"img.mosflower.cn\", \"tips.gamevv" +
            "ip.com\", \"ehwe.yhdtns.com\", \"xdn.cqqc3.com\", \"www.jixunkyy.cn\", \"sp.chemacid.cn\", \"hm.baidu.com\", \"s9.cnzz.com" +
            "\", \"z6.cnzz.com\", \"um.cavuc.com\", \"mav.mavuz.com\", \"wofwk.aoidf3.com\", \"z5.cnzz.com\", \"xc.hubeijieshikj.cn\", \"" +
            "tj.tianwenhu.com\", \"xg.gars57.cn\", \"k.jinxiuzhilv.com\", \"cdn.bootcss.com\", \"ppl.xunzhuo123.com\", \"xomk.jiangju" +
            "nmh.top\", \"img.xunzhuo123.com\", \"z1.cnzz.com\", \"s13.cnzz.com\", \"xg.huataisangao.cn\", \"z7.cnzz.com\", \"xg.huatai" +
            "sangao.cn\", \"z2.cnzz.com\", \"s96.cnzz.com\", \"q11.cnzz.com\", \"thy.dacedsfa.cn\", \"xg.whsbpw.cn\", \"s19.cnzz.com\", " +
            "\"z8.cnzz.com\", \"s4.cnzz.com\", \"f5w.as12df.top\", \"ae01.alicdn.com\", \"www.92424.cn\", \"k.wudejia.com\", \"vivovip.m" +
            "mszxc.top\", \"qiu.xixiqiu.com\", \"cdnjs.hnfenxun.com\", \"cms.qdwght.com\"], \"defaultConfigCalls\": [\"safeJsonString" +
            ":spider\", \"safeJsonString:jarCache\", \"safeJsonString:danmaku\", \"safeJsonString:wallpaper\", \"safeJsonString:log" +
            "o\", \"safeJsonInt:searchable\", \"safeJsonInt:quickSearch\", \"safeJsonInt:push\", \"safeJsonInt:indexs\", \"safeJsonIn" +
            "t:changeable\", \"safeJsonInt:filterable\", \"safeJsonString:playUrl\", \"safeJsonString:ext\", \"safeJsonString:jar\"," +
            " \"safeJsonInt:playerType\", \"safeJsonStringList:categories\", \"safeJsonInt:timeout\", \"safeJsonString:click\", \"sa" +
            "feJsonString:style\", \"safeJsonString:category\", \"safeJsonString:genre\", \"safeJsonInt:hide\", \"safeJsonString:he" +
            "ader\", \"safeJsonStringList:flags\"], \"hawkCalls\": [\"put:live_group_list\", \"get:home_api\", \"put:home_api\", \"get:" +
            "api_url\", \"get:live_api_url\", \"get:live_api_history\", \"put:doh_json\"], \"hawkStore\": {\"doh_json\": \"\", \"home_api" +
            "\": \"a\", \"live_group_list\": \"[]\"}, \"logCalls\": [\"i:echo-load-config_live\", \"i:echo-api-config-----------load\"]," +
            " \"okGoCalls\": [\"setProxyList:null\", \"setDnsList\"], \"proxyRuleCalls\": [], \"rulerCalls\": [], \"state\": {\"configLi" +
            "vesIsNull\": true, \"danmaku\": \"\", \"defaultParse\": null, \"homeKey\": \"a\", \"jarCache\": \"true\", \"liveGroupRows\": [[" +
            "], [\"默认\", \"16:9\", \"4:3\", \"填充\", \"原始\", \"裁剪\"], [\"ijk硬解\", \"ijk软解\", \"exo\"], [\"5s\", \"10s\", \"15s\", \"20s\", \"25s\", \"30s" +
            "\"], [\"显示时间\", \"显示网速\", \"换台反转\", \"跨选分类\"], [], []], \"liveGroups\": 7, \"logo\": \"\", \"myHosts\": {\"h1\": \"v1\", \"h2\": \"v2\"" +
            "}, \"parseBeans\": [], \"sourceBeans\": [{\"api\": \"http://a\", \"categories\": [], \"category\": \"\", \"changeable\": 1, \"c" +
            "lick\": \"\", \"ext\": \"\", \"filterable\": 1, \"genre\": \"\", \"header\": \"\", \"hide\": 0, \"indexs\": 0, \"jar\": \"\", \"key\": \"a" +
            "\", \"name\": \"a\", \"playerType\": -1, \"playerUrl\": \"\", \"push\": 0, \"quickSearch\": 1, \"searchable\": 1, \"style\": \"\", " +
            "\"timeout\": 0, \"type\": 3}], \"sourceKeys\": [\"a\"], \"spider\": \"\", \"vipParseFlags\": [], \"wallpaper\": \"\"}, \"webSniff" +
            "Calls\": [\"load:null:null\"]}, \"parseJson-incomplete-site\": {\"ads\": [\"mimg.0c1q0l.cn\", \"www.googletagmanager.com" +
            "\", \"www.google-analytics.com\", \"mc.usihnbcq.cn\", \"mg.g1mm3d.cn\", \"mscs.svaeuzh.cn\", \"cnzz.hhttm.top\", \"tp.vinu" +
            "xhome.com\", \"cnzz.mmstat.com\", \"www.baihuillq.com\", \"s23.cnzz.com\", \"z3.cnzz.com\", \"c.cnzz.com\", \"stj.v1vo.top" +
            "\", \"z12.cnzz.com\", \"img.mosflower.cn\", \"tips.gamevvip.com\", \"ehwe.yhdtns.com\", \"xdn.cqqc3.com\", \"www.jixunkyy." +
            "cn\", \"sp.chemacid.cn\", \"hm.baidu.com\", \"s9.cnzz.com\", \"z6.cnzz.com\", \"um.cavuc.com\", \"mav.mavuz.com\", \"wofwk.a" +
            "oidf3.com\", \"z5.cnzz.com\", \"xc.hubeijieshikj.cn\", \"tj.tianwenhu.com\", \"xg.gars57.cn\", \"k.jinxiuzhilv.com\", \"cd" +
            "n.bootcss.com\", \"ppl.xunzhuo123.com\", \"xomk.jiangjunmh.top\", \"img.xunzhuo123.com\", \"z1.cnzz.com\", \"s13.cnzz.co" +
            "m\", \"xg.huataisangao.cn\", \"z7.cnzz.com\", \"xg.huataisangao.cn\", \"z2.cnzz.com\", \"s96.cnzz.com\", \"q11.cnzz.com\", " +
            "\"thy.dacedsfa.cn\", \"xg.whsbpw.cn\", \"s19.cnzz.com\", \"z8.cnzz.com\", \"s4.cnzz.com\", \"f5w.as12df.top\", \"ae01.alicd" +
            "n.com\", \"www.92424.cn\", \"k.wudejia.com\", \"vivovip.mmszxc.top\", \"qiu.xixiqiu.com\", \"cdnjs.hnfenxun.com\", \"cms.q" +
            "dwght.com\"], \"defaultConfigCalls\": [\"safeJsonString:spider\", \"safeJsonString:jarCache\", \"safeJsonString:danmak" +
            "u\", \"safeJsonString:wallpaper\", \"safeJsonString:logo\", \"safeJsonInt:searchable\", \"safeJsonInt:quickSearch\", \"s" +
            "afeJsonInt:push\", \"safeJsonInt:indexs\", \"safeJsonInt:changeable\", \"safeJsonInt:filterable\", \"safeJsonString:pl" +
            "ayUrl\", \"safeJsonString:ext\", \"safeJsonString:jar\", \"safeJsonInt:playerType\", \"safeJsonStringList:categories\"," +
            " \"safeJsonInt:timeout\", \"safeJsonString:click\", \"safeJsonString:style\", \"safeJsonString:category\", \"safeJsonSt" +
            "ring:genre\", \"safeJsonInt:hide\", \"safeJsonString:header\", \"safeJsonStringList:flags\"], \"hawkCalls\": [\"put:live" +
            "_group_list\", \"get:home_api\", \"put:home_api\", \"get:api_url\", \"get:live_api_url\", \"get:live_api_history\", \"put:" +
            "doh_json\"], \"hawkStore\": {\"doh_json\": \"\", \"home_api\": \"good\", \"live_group_list\": \"[]\"}, \"logCalls\": [\"i:echo-s" +
            "kip incomplete site config: {\\\"key\\\":\\\"bad\\\",\\\"api\\\":\\\"http://bad\\\"}\", \"i:echo-load-config_live\", \"i:echo-api-" +
            "config-----------load\"], \"okGoCalls\": [\"setProxyList:null\", \"setDnsList\"], \"proxyRuleCalls\": [], \"rulerCalls\":" +
            " [], \"state\": {\"configLivesIsNull\": true, \"danmaku\": \"\", \"defaultParse\": null, \"homeKey\": \"good\", \"jarCache\": " +
            "\"true\", \"liveGroupRows\": [[], [\"默认\", \"16:9\", \"4:3\", \"填充\", \"原始\", \"裁剪\"], [\"ijk硬解\", \"ijk软解\", \"exo\"], [\"5s\", \"10s\"" +
            ", \"15s\", \"20s\", \"25s\", \"30s\"], [\"显示时间\", \"显示网速\", \"换台反转\", \"跨选分类\"], [], []], \"liveGroups\": 7, \"logo\": \"\", \"myHost" +
            "s\": {}, \"parseBeans\": [], \"sourceBeans\": [{\"api\": \"http://good\", \"categories\": [], \"category\": \"\", \"changeable" +
            "\": 1, \"click\": \"\", \"ext\": \"\", \"filterable\": 1, \"genre\": \"\", \"header\": \"\", \"hide\": 0, \"indexs\": 0, \"jar\": \"\", \"" +
            "key\": \"good\", \"name\": \"good\", \"playerType\": -1, \"playerUrl\": \"\", \"push\": 0, \"quickSearch\": 1, \"searchable\": 1," +
            " \"style\": \"\", \"timeout\": 0, \"type\": 3}], \"sourceKeys\": [\"good\"], \"spider\": \"\", \"vipParseFlags\": [], \"wallpaper" +
            "\": \"\"}, \"webSniffCalls\": [\"load:null:null\"]}, \"parseJson-live-skip\": {\"ads\": [\"mimg.0c1q0l.cn\", \"www.googletag" +
            "manager.com\", \"www.google-analytics.com\", \"mc.usihnbcq.cn\", \"mg.g1mm3d.cn\", \"mscs.svaeuzh.cn\", \"cnzz.hhttm.top" +
            "\", \"tp.vinuxhome.com\", \"cnzz.mmstat.com\", \"www.baihuillq.com\", \"s23.cnzz.com\", \"z3.cnzz.com\", \"c.cnzz.com\", \"s" +
            "tj.v1vo.top\", \"z12.cnzz.com\", \"img.mosflower.cn\", \"tips.gamevvip.com\", \"ehwe.yhdtns.com\", \"xdn.cqqc3.com\", \"ww" +
            "w.jixunkyy.cn\", \"sp.chemacid.cn\", \"hm.baidu.com\", \"s9.cnzz.com\", \"z6.cnzz.com\", \"um.cavuc.com\", \"mav.mavuz.com" +
            "\", \"wofwk.aoidf3.com\", \"z5.cnzz.com\", \"xc.hubeijieshikj.cn\", \"tj.tianwenhu.com\", \"xg.gars57.cn\", \"k.jinxiuzhil" +
            "v.com\", \"cdn.bootcss.com\", \"ppl.xunzhuo123.com\", \"xomk.jiangjunmh.top\", \"img.xunzhuo123.com\", \"z1.cnzz.com\", \"" +
            "s13.cnzz.com\", \"xg.huataisangao.cn\", \"z7.cnzz.com\", \"xg.huataisangao.cn\", \"z2.cnzz.com\", \"s96.cnzz.com\", \"q11." +
            "cnzz.com\", \"thy.dacedsfa.cn\", \"xg.whsbpw.cn\", \"s19.cnzz.com\", \"z8.cnzz.com\", \"s4.cnzz.com\", \"f5w.as12df.top\", " +
            "\"ae01.alicdn.com\", \"www.92424.cn\", \"k.wudejia.com\", \"vivovip.mmszxc.top\", \"qiu.xixiqiu.com\", \"cdnjs.hnfenxun.c" +
            "om\", \"cms.qdwght.com\"], \"defaultConfigCalls\": [\"safeJsonString:spider\", \"safeJsonString:jarCache\", \"safeJsonSt" +
            "ring:danmaku\", \"safeJsonString:wallpaper\", \"safeJsonString:logo\", \"safeJsonInt:searchable\", \"safeJsonInt:quick" +
            "Search\", \"safeJsonInt:push\", \"safeJsonInt:indexs\", \"safeJsonInt:changeable\", \"safeJsonInt:filterable\", \"safeJs" +
            "onString:playUrl\", \"safeJsonString:ext\", \"safeJsonString:jar\", \"safeJsonInt:playerType\", \"safeJsonStringList:c" +
            "ategories\", \"safeJsonInt:timeout\", \"safeJsonString:click\", \"safeJsonString:style\", \"safeJsonString:category\", " +
            "\"safeJsonString:genre\", \"safeJsonInt:hide\", \"safeJsonString:header\", \"safeJsonStringList:flags\"], \"hawkCalls\":" +
            " [\"put:live_group_list\", \"get:home_api\", \"put:home_api\", \"get:api_url\", \"get:live_api_url\", \"get:live_api_hist" +
            "ory\", \"put:doh_json\"], \"hawkStore\": {\"doh_json\": \"\", \"home_api\": \"a\", \"live_api_url\": \"http://cfg/api.json\", \"" +
            "live_group_list\": \"[]\"}, \"logCalls\": [\"i:echo-load-config_live\", \"i:echo-api-config-----------load\"], \"okGoCal" +
            "ls\": [\"setProxyList:null\", \"setDnsList\"], \"proxyRuleCalls\": [], \"rulerCalls\": [], \"state\": {\"configLivesIsNull" +
            "\": true, \"danmaku\": \"\", \"defaultParse\": null, \"homeKey\": \"a\", \"jarCache\": \"true\", \"liveGroupRows\": [[], [\"默认\"," +
            " \"16:9\", \"4:3\", \"填充\", \"原始\", \"裁剪\"], [\"ijk硬解\", \"ijk软解\", \"exo\"], [\"5s\", \"10s\", \"15s\", \"20s\", \"25s\", \"30s\"], [\"显示时" +
            "间\", \"显示网速\", \"换台反转\", \"跨选分类\"], [], []], \"liveGroups\": 7, \"logo\": \"\", \"myHosts\": {}, \"parseBeans\": [], \"sourceBea" +
            "ns\": [{\"api\": \"http://a\", \"categories\": [], \"category\": \"\", \"changeable\": 1, \"click\": \"\", \"ext\": \"\", \"filterab" +
            "le\": 1, \"genre\": \"\", \"header\": \"\", \"hide\": 0, \"indexs\": 0, \"jar\": \"\", \"key\": \"a\", \"name\": \"a\", \"playerType\": -" +
            "1, \"playerUrl\": \"\", \"push\": 0, \"quickSearch\": 1, \"searchable\": 1, \"style\": \"\", \"timeout\": 0, \"type\": 3}], \"sou" +
            "rceKeys\": [\"a\"], \"spider\": \"\", \"vipParseFlags\": [], \"wallpaper\": \"\"}, \"webSniffCalls\": [\"load:null:null\"]}, \"p" +
            "arseJson-minimal\": {\"ads\": [\"mimg.0c1q0l.cn\", \"www.googletagmanager.com\", \"www.google-analytics.com\", \"mc.usih" +
            "nbcq.cn\", \"mg.g1mm3d.cn\", \"mscs.svaeuzh.cn\", \"cnzz.hhttm.top\", \"tp.vinuxhome.com\", \"cnzz.mmstat.com\", \"www.bai" +
            "huillq.com\", \"s23.cnzz.com\", \"z3.cnzz.com\", \"c.cnzz.com\", \"stj.v1vo.top\", \"z12.cnzz.com\", \"img.mosflower.cn\", " +
            "\"tips.gamevvip.com\", \"ehwe.yhdtns.com\", \"xdn.cqqc3.com\", \"www.jixunkyy.cn\", \"sp.chemacid.cn\", \"hm.baidu.com\", " +
            "\"s9.cnzz.com\", \"z6.cnzz.com\", \"um.cavuc.com\", \"mav.mavuz.com\", \"wofwk.aoidf3.com\", \"z5.cnzz.com\", \"xc.hubeijie" +
            "shikj.cn\", \"tj.tianwenhu.com\", \"xg.gars57.cn\", \"k.jinxiuzhilv.com\", \"cdn.bootcss.com\", \"ppl.xunzhuo123.com\", \"" +
            "xomk.jiangjunmh.top\", \"img.xunzhuo123.com\", \"z1.cnzz.com\", \"s13.cnzz.com\", \"xg.huataisangao.cn\", \"z7.cnzz.com\"" +
            ", \"xg.huataisangao.cn\", \"z2.cnzz.com\", \"s96.cnzz.com\", \"q11.cnzz.com\", \"thy.dacedsfa.cn\", \"xg.whsbpw.cn\", \"s19" +
            ".cnzz.com\", \"z8.cnzz.com\", \"s4.cnzz.com\", \"f5w.as12df.top\", \"ae01.alicdn.com\", \"www.92424.cn\", \"k.wudejia.com\"" +
            ", \"vivovip.mmszxc.top\", \"qiu.xixiqiu.com\", \"cdnjs.hnfenxun.com\", \"cms.qdwght.com\"], \"defaultConfigCalls\": [\"sa" +
            "feJsonString:spider\", \"safeJsonString:jarCache\", \"safeJsonString:danmaku\", \"safeJsonString:wallpaper\", \"safeJs" +
            "onString:logo\", \"safeJsonInt:searchable\", \"safeJsonInt:quickSearch\", \"safeJsonInt:push\", \"safeJsonInt:indexs\"," +
            " \"safeJsonInt:changeable\", \"safeJsonInt:filterable\", \"safeJsonString:playUrl\", \"safeJsonString:ext\", \"safeJson" +
            "String:jar\", \"safeJsonInt:playerType\", \"safeJsonStringList:categories\", \"safeJsonInt:timeout\", \"safeJsonString" +
            ":click\", \"safeJsonString:style\", \"safeJsonString:category\", \"safeJsonString:genre\", \"safeJsonInt:hide\", \"safeJ" +
            "sonString:header\", \"safeJsonStringList:flags\"], \"hawkCalls\": [\"put:live_group_list\", \"get:home_api\", \"put:home" +
            "_api\", \"get:api_url\", \"get:live_api_url\", \"get:live_api_history\", \"put:doh_json\"], \"hawkStore\": {\"doh_json\": \"" +
            "\", \"home_api\": \"a\", \"live_group_list\": \"[]\"}, \"logCalls\": [\"i:echo-load-config_live\", \"i:echo-api-config------" +
            "-----load\"], \"okGoCalls\": [\"setProxyList:null\", \"setDnsList\"], \"proxyRuleCalls\": [], \"rulerCalls\": [], \"state\"" +
            ": {\"configLivesIsNull\": true, \"danmaku\": \"\", \"defaultParse\": null, \"homeKey\": \"a\", \"jarCache\": \"true\", \"liveGr" +
            "oupRows\": [[], [\"默认\", \"16:9\", \"4:3\", \"填充\", \"原始\", \"裁剪\"], [\"ijk硬解\", \"ijk软解\", \"exo\"], [\"5s\", \"10s\", \"15s\", \"20s\"," +
            " \"25s\", \"30s\"], [\"显示时间\", \"显示网速\", \"换台反转\", \"跨选分类\"], [], []], \"liveGroups\": 7, \"logo\": \"\", \"myHosts\": {}, \"parseB" +
            "eans\": [], \"sourceBeans\": [{\"api\": \"http://a\", \"categories\": [], \"category\": \"\", \"changeable\": 1, \"click\": \"\"," +
            " \"ext\": \"\", \"filterable\": 1, \"genre\": \"\", \"header\": \"\", \"hide\": 0, \"indexs\": 0, \"jar\": \"\", \"key\": \"a\", \"name\":" +
            " \"a\", \"playerType\": -1, \"playerUrl\": \"\", \"push\": 0, \"quickSearch\": 1, \"searchable\": 1, \"style\": \"\", \"timeout\":" +
            " 0, \"type\": 3}], \"sourceKeys\": [\"a\"], \"spider\": \"\", \"vipParseFlags\": [], \"wallpaper\": \"\"}, \"webSniffCalls\": [\"" +
            "load:null:null\"]}, \"parseJson-parses\": {\"ads\": [\"mimg.0c1q0l.cn\", \"www.googletagmanager.com\", \"www.google-anal" +
            "ytics.com\", \"mc.usihnbcq.cn\", \"mg.g1mm3d.cn\", \"mscs.svaeuzh.cn\", \"cnzz.hhttm.top\", \"tp.vinuxhome.com\", \"cnzz.m" +
            "mstat.com\", \"www.baihuillq.com\", \"s23.cnzz.com\", \"z3.cnzz.com\", \"c.cnzz.com\", \"stj.v1vo.top\", \"z12.cnzz.com\", " +
            "\"img.mosflower.cn\", \"tips.gamevvip.com\", \"ehwe.yhdtns.com\", \"xdn.cqqc3.com\", \"www.jixunkyy.cn\", \"sp.chemacid.c" +
            "n\", \"hm.baidu.com\", \"s9.cnzz.com\", \"z6.cnzz.com\", \"um.cavuc.com\", \"mav.mavuz.com\", \"wofwk.aoidf3.com\", \"z5.cnz" +
            "z.com\", \"xc.hubeijieshikj.cn\", \"tj.tianwenhu.com\", \"xg.gars57.cn\", \"k.jinxiuzhilv.com\", \"cdn.bootcss.com\", \"pp" +
            "l.xunzhuo123.com\", \"xomk.jiangjunmh.top\", \"img.xunzhuo123.com\", \"z1.cnzz.com\", \"s13.cnzz.com\", \"xg.huataisanga" +
            "o.cn\", \"z7.cnzz.com\", \"xg.huataisangao.cn\", \"z2.cnzz.com\", \"s96.cnzz.com\", \"q11.cnzz.com\", \"thy.dacedsfa.cn\", " +
            "\"xg.whsbpw.cn\", \"s19.cnzz.com\", \"z8.cnzz.com\", \"s4.cnzz.com\", \"f5w.as12df.top\", \"ae01.alicdn.com\", \"www.92424." +
            "cn\", \"k.wudejia.com\", \"vivovip.mmszxc.top\", \"qiu.xixiqiu.com\", \"cdnjs.hnfenxun.com\", \"cms.qdwght.com\"], \"defau" +
            "ltConfigCalls\": [\"safeJsonString:spider\", \"safeJsonString:jarCache\", \"safeJsonString:danmaku\", \"safeJsonString" +
            ":wallpaper\", \"safeJsonString:logo\", \"safeJsonInt:searchable\", \"safeJsonInt:quickSearch\", \"safeJsonInt:push\", \"" +
            "safeJsonInt:indexs\", \"safeJsonInt:changeable\", \"safeJsonInt:filterable\", \"safeJsonString:playUrl\", \"safeJsonSt" +
            "ring:ext\", \"safeJsonString:jar\", \"safeJsonInt:playerType\", \"safeJsonStringList:categories\", \"safeJsonInt:timeo" +
            "ut\", \"safeJsonString:click\", \"safeJsonString:style\", \"safeJsonString:category\", \"safeJsonString:genre\", \"safeJ" +
            "sonInt:hide\", \"safeJsonString:header\", \"safeJsonStringList:flags\", \"safeJsonString:click\", \"safeJsonInt:type\"," +
            " \"safeJsonString:click\", \"safeJsonInt:type\"], \"hawkCalls\": [\"put:live_group_list\", \"get:home_api\", \"put:home_a" +
            "pi\", \"get:api_url\", \"get:parse_default\", \"put:parse_default\", \"get:live_api_url\", \"get:live_api_history\", \"put" +
            ":doh_json\"], \"hawkStore\": {\"doh_json\": \"\", \"home_api\": \"a\", \"live_group_list\": \"[]\", \"parse_default\": \"超级解析\"}," +
            " \"logCalls\": [\"i:echo-load-config_live\", \"i:echo-api-config-----------load\"], \"okGoCalls\": [\"setProxyList:null" +
            "\", \"setDnsList\"], \"proxyRuleCalls\": [], \"rulerCalls\": [], \"state\": {\"configLivesIsNull\": true, \"danmaku\": \"\", " +
            "\"defaultParse\": \"超级解析\", \"homeKey\": \"a\", \"jarCache\": \"true\", \"liveGroupRows\": [[], [\"默认\", \"16:9\", \"4:3\", \"填充\", " +
            "\"原始\", \"裁剪\"], [\"ijk硬解\", \"ijk软解\", \"exo\"], [\"5s\", \"10s\", \"15s\", \"20s\", \"25s\", \"30s\"], [\"显示时间\", \"显示网速\", \"换台反转\", \"跨" +
            "选分类\"], [], []], \"liveGroups\": 7, \"logo\": \"\", \"myHosts\": {}, \"parseBeans\": [{\"click\": null, \"ext\": \"\", \"isDefau" +
            "lt\": true, \"name\": \"超级解析\", \"type\": 4, \"url\": \"SuperParse\"}, {\"click\": \"c1\", \"ext\": \"{\\\"k\\\":\\\"v\\\"}\", \"isDefault" +
            "\": false, \"name\": \"P1\", \"type\": 1, \"url\": \"http://p1\"}, {\"click\": \"\", \"ext\": \"\", \"isDefault\": false, \"name\": \"" +
            "P2\", \"type\": 0, \"url\": \"http://p2\"}], \"sourceBeans\": [{\"api\": \"http://a\", \"categories\": [], \"category\": \"\", \"c" +
            "hangeable\": 1, \"click\": \"\", \"ext\": \"\", \"filterable\": 1, \"genre\": \"\", \"header\": \"\", \"hide\": 0, \"indexs\": 0, \"ja" +
            "r\": \"\", \"key\": \"a\", \"name\": \"a\", \"playerType\": -1, \"playerUrl\": \"\", \"push\": 0, \"quickSearch\": 1, \"searchable\":" +
            " 1, \"style\": \"\", \"timeout\": 0, \"type\": 3}], \"sourceKeys\": [\"a\"], \"spider\": \"\", \"vipParseFlags\": [], \"wallpaper" +
            "\": \"\"}, \"webSniffCalls\": [\"load:null:null\"]}, \"parseJson-parses-default\": {\"ads\": [\"mimg.0c1q0l.cn\", \"www.goog" +
            "letagmanager.com\", \"www.google-analytics.com\", \"mc.usihnbcq.cn\", \"mg.g1mm3d.cn\", \"mscs.svaeuzh.cn\", \"cnzz.hhtt" +
            "m.top\", \"tp.vinuxhome.com\", \"cnzz.mmstat.com\", \"www.baihuillq.com\", \"s23.cnzz.com\", \"z3.cnzz.com\", \"c.cnzz.com" +
            "\", \"stj.v1vo.top\", \"z12.cnzz.com\", \"img.mosflower.cn\", \"tips.gamevvip.com\", \"ehwe.yhdtns.com\", \"xdn.cqqc3.com\"" +
            ", \"www.jixunkyy.cn\", \"sp.chemacid.cn\", \"hm.baidu.com\", \"s9.cnzz.com\", \"z6.cnzz.com\", \"um.cavuc.com\", \"mav.mavu" +
            "z.com\", \"wofwk.aoidf3.com\", \"z5.cnzz.com\", \"xc.hubeijieshikj.cn\", \"tj.tianwenhu.com\", \"xg.gars57.cn\", \"k.jinxi" +
            "uzhilv.com\", \"cdn.bootcss.com\", \"ppl.xunzhuo123.com\", \"xomk.jiangjunmh.top\", \"img.xunzhuo123.com\", \"z1.cnzz.co" +
            "m\", \"s13.cnzz.com\", \"xg.huataisangao.cn\", \"z7.cnzz.com\", \"xg.huataisangao.cn\", \"z2.cnzz.com\", \"s96.cnzz.com\", " +
            "\"q11.cnzz.com\", \"thy.dacedsfa.cn\", \"xg.whsbpw.cn\", \"s19.cnzz.com\", \"z8.cnzz.com\", \"s4.cnzz.com\", \"f5w.as12df.t" +
            "op\", \"ae01.alicdn.com\", \"www.92424.cn\", \"k.wudejia.com\", \"vivovip.mmszxc.top\", \"qiu.xixiqiu.com\", \"cdnjs.hnfen" +
            "xun.com\", \"cms.qdwght.com\"], \"defaultConfigCalls\": [\"safeJsonString:spider\", \"safeJsonString:jarCache\", \"safeJ" +
            "sonString:danmaku\", \"safeJsonString:wallpaper\", \"safeJsonString:logo\", \"safeJsonInt:searchable\", \"safeJsonInt:" +
            "quickSearch\", \"safeJsonInt:push\", \"safeJsonInt:indexs\", \"safeJsonInt:changeable\", \"safeJsonInt:filterable\", \"s" +
            "afeJsonString:playUrl\", \"safeJsonString:ext\", \"safeJsonString:jar\", \"safeJsonInt:playerType\", \"safeJsonStringL" +
            "ist:categories\", \"safeJsonInt:timeout\", \"safeJsonString:click\", \"safeJsonString:style\", \"safeJsonString:catego" +
            "ry\", \"safeJsonString:genre\", \"safeJsonInt:hide\", \"safeJsonString:header\", \"safeJsonStringList:flags\", \"safeJso" +
            "nString:click\", \"safeJsonInt:type\", \"safeJsonString:click\", \"safeJsonInt:type\"], \"hawkCalls\": [\"put:live_group" +
            "_list\", \"get:home_api\", \"put:home_api\", \"get:api_url\", \"get:parse_default\", \"put:parse_default\", \"get:live_api" +
            "_url\", \"get:live_api_history\", \"put:doh_json\"], \"hawkStore\": {\"doh_json\": \"\", \"home_api\": \"a\", \"live_group_lis" +
            "t\": \"[]\", \"parse_default\": \"P2\"}, \"logCalls\": [\"i:echo-load-config_live\", \"i:echo-api-config-----------load\"]," +
            " \"okGoCalls\": [\"setProxyList:null\", \"setDnsList\"], \"proxyRuleCalls\": [], \"rulerCalls\": [], \"state\": {\"configLi" +
            "vesIsNull\": true, \"danmaku\": \"\", \"defaultParse\": \"P2\", \"homeKey\": \"a\", \"jarCache\": \"true\", \"liveGroupRows\": [[" +
            "], [\"默认\", \"16:9\", \"4:3\", \"填充\", \"原始\", \"裁剪\"], [\"ijk硬解\", \"ijk软解\", \"exo\"], [\"5s\", \"10s\", \"15s\", \"20s\", \"25s\", \"30s" +
            "\"], [\"显示时间\", \"显示网速\", \"换台反转\", \"跨选分类\"], [], []], \"liveGroups\": 7, \"logo\": \"\", \"myHosts\": {}, \"parseBeans\": [{\"cl" +
            "ick\": null, \"ext\": \"\", \"isDefault\": false, \"name\": \"超级解析\", \"type\": 4, \"url\": \"SuperParse\"}, {\"click\": \"\", \"ext" +
            "\": \"\", \"isDefault\": false, \"name\": \"P1\", \"type\": 0, \"url\": \"http://p1\"}, {\"click\": \"\", \"ext\": \"\", \"isDefault\":" +
            " true, \"name\": \"P2\", \"type\": 0, \"url\": \"http://p2\"}], \"sourceBeans\": [{\"api\": \"http://a\", \"categories\": [], \"c" +
            "ategory\": \"\", \"changeable\": 1, \"click\": \"\", \"ext\": \"\", \"filterable\": 1, \"genre\": \"\", \"header\": \"\", \"hide\": 0, " +
            "\"indexs\": 0, \"jar\": \"\", \"key\": \"a\", \"name\": \"a\", \"playerType\": -1, \"playerUrl\": \"\", \"push\": 0, \"quickSearch\": " +
            "1, \"searchable\": 1, \"style\": \"\", \"timeout\": 0, \"type\": 3}], \"sourceKeys\": [\"a\"], \"spider\": \"\", \"vipParseFlags\"" +
            ": [], \"wallpaper\": \"\"}, \"webSniffCalls\": [\"load:null:null\"]}, \"parseJson-py-filterable\": {\"ads\": [\"mimg.0c1q0l" +
            ".cn\", \"www.googletagmanager.com\", \"www.google-analytics.com\", \"mc.usihnbcq.cn\", \"mg.g1mm3d.cn\", \"mscs.svaeuzh." +
            "cn\", \"cnzz.hhttm.top\", \"tp.vinuxhome.com\", \"cnzz.mmstat.com\", \"www.baihuillq.com\", \"s23.cnzz.com\", \"z3.cnzz.co" +
            "m\", \"c.cnzz.com\", \"stj.v1vo.top\", \"z12.cnzz.com\", \"img.mosflower.cn\", \"tips.gamevvip.com\", \"ehwe.yhdtns.com\", " +
            "\"xdn.cqqc3.com\", \"www.jixunkyy.cn\", \"sp.chemacid.cn\", \"hm.baidu.com\", \"s9.cnzz.com\", \"z6.cnzz.com\", \"um.cavuc." +
            "com\", \"mav.mavuz.com\", \"wofwk.aoidf3.com\", \"z5.cnzz.com\", \"xc.hubeijieshikj.cn\", \"tj.tianwenhu.com\", \"xg.gars5" +
            "7.cn\", \"k.jinxiuzhilv.com\", \"cdn.bootcss.com\", \"ppl.xunzhuo123.com\", \"xomk.jiangjunmh.top\", \"img.xunzhuo123.co" +
            "m\", \"z1.cnzz.com\", \"s13.cnzz.com\", \"xg.huataisangao.cn\", \"z7.cnzz.com\", \"xg.huataisangao.cn\", \"z2.cnzz.com\", \"" +
            "s96.cnzz.com\", \"q11.cnzz.com\", \"thy.dacedsfa.cn\", \"xg.whsbpw.cn\", \"s19.cnzz.com\", \"z8.cnzz.com\", \"s4.cnzz.com\"" +
            ", \"f5w.as12df.top\", \"ae01.alicdn.com\", \"www.92424.cn\", \"k.wudejia.com\", \"vivovip.mmszxc.top\", \"qiu.xixiqiu.com" +
            "\", \"cdnjs.hnfenxun.com\", \"cms.qdwght.com\"], \"defaultConfigCalls\": [\"safeJsonString:spider\", \"safeJsonString:ja" +
            "rCache\", \"safeJsonString:danmaku\", \"safeJsonString:wallpaper\", \"safeJsonString:logo\", \"safeJsonInt:searchable\"" +
            ", \"safeJsonInt:quickSearch\", \"safeJsonInt:push\", \"safeJsonInt:indexs\", \"safeJsonInt:changeable\", \"safeJsonStri" +
            "ng:playUrl\", \"safeJsonString:ext\", \"safeJsonString:jar\", \"safeJsonInt:playerType\", \"safeJsonStringList:categor" +
            "ies\", \"safeJsonInt:timeout\", \"safeJsonString:click\", \"safeJsonString:style\", \"safeJsonString:category\", \"safeJ" +
            "sonString:genre\", \"safeJsonInt:hide\", \"safeJsonString:header\", \"safeJsonStringList:flags\"], \"hawkCalls\": [\"put" +
            ":live_group_list\", \"get:home_api\", \"put:home_api\", \"get:api_url\", \"get:live_api_url\", \"get:live_api_history\", " +
            "\"put:doh_json\"], \"hawkStore\": {\"doh_json\": \"\", \"home_api\": \"py_x\", \"live_group_list\": \"[]\"}, \"logCalls\": [\"i:e" +
            "cho-load-config_live\", \"i:echo-api-config-----------load\"], \"okGoCalls\": [\"setProxyList:null\", \"setDnsList\"], " +
            "\"proxyRuleCalls\": [], \"rulerCalls\": [], \"state\": {\"configLivesIsNull\": true, \"danmaku\": \"\", \"defaultParse\": nu" +
            "ll, \"homeKey\": \"py_x\", \"jarCache\": \"true\", \"liveGroupRows\": [[], [\"默认\", \"16:9\", \"4:3\", \"填充\", \"原始\", \"裁剪\"], [\"ij" +
            "k硬解\", \"ijk软解\", \"exo\"], [\"5s\", \"10s\", \"15s\", \"20s\", \"25s\", \"30s\"], [\"显示时间\", \"显示网速\", \"换台反转\", \"跨选分类\"], [], []], \"" +
            "liveGroups\": 7, \"logo\": \"\", \"myHosts\": {}, \"parseBeans\": [], \"sourceBeans\": [{\"api\": \"http://py\", \"categories\"" +
            ": [], \"category\": \"\", \"changeable\": 1, \"click\": \"\", \"ext\": \"\", \"filterable\": 1, \"genre\": \"\", \"header\": \"\", \"hi" +
            "de\": 0, \"indexs\": 0, \"jar\": \"\", \"key\": \"py_x\", \"name\": \"py_x\", \"playerType\": -1, \"playerUrl\": \"\", \"push\": 0, \"" +
            "quickSearch\": 1, \"searchable\": 1, \"style\": \"\", \"timeout\": 0, \"type\": 3}], \"sourceKeys\": [\"py_x\"], \"spider\": \"\"" +
            ", \"vipParseFlags\": [], \"wallpaper\": \"\"}, \"webSniffCalls\": [\"load:null:null\"]}, \"parseJson-rules\": {\"ads\": [\"mi" +
            "mg.0c1q0l.cn\", \"www.googletagmanager.com\", \"www.google-analytics.com\", \"mc.usihnbcq.cn\", \"mg.g1mm3d.cn\", \"mscs" +
            ".svaeuzh.cn\", \"cnzz.hhttm.top\", \"tp.vinuxhome.com\", \"cnzz.mmstat.com\", \"www.baihuillq.com\", \"s23.cnzz.com\", \"z" +
            "3.cnzz.com\", \"c.cnzz.com\", \"stj.v1vo.top\", \"z12.cnzz.com\", \"img.mosflower.cn\", \"tips.gamevvip.com\", \"ehwe.yhdt" +
            "ns.com\", \"xdn.cqqc3.com\", \"www.jixunkyy.cn\", \"sp.chemacid.cn\", \"hm.baidu.com\", \"s9.cnzz.com\", \"z6.cnzz.com\", \"" +
            "um.cavuc.com\", \"mav.mavuz.com\", \"wofwk.aoidf3.com\", \"z5.cnzz.com\", \"xc.hubeijieshikj.cn\", \"tj.tianwenhu.com\", " +
            "\"xg.gars57.cn\", \"k.jinxiuzhilv.com\", \"cdn.bootcss.com\", \"ppl.xunzhuo123.com\", \"xomk.jiangjunmh.top\", \"img.xunz" +
            "huo123.com\", \"z1.cnzz.com\", \"s13.cnzz.com\", \"xg.huataisangao.cn\", \"z7.cnzz.com\", \"xg.huataisangao.cn\", \"z2.cnz" +
            "z.com\", \"s96.cnzz.com\", \"q11.cnzz.com\", \"thy.dacedsfa.cn\", \"xg.whsbpw.cn\", \"s19.cnzz.com\", \"z8.cnzz.com\", \"s4." +
            "cnzz.com\", \"f5w.as12df.top\", \"ae01.alicdn.com\", \"www.92424.cn\", \"k.wudejia.com\", \"vivovip.mmszxc.top\", \"qiu.xi" +
            "xiqiu.com\", \"cdnjs.hnfenxun.com\", \"cms.qdwght.com\"], \"defaultConfigCalls\": [\"safeJsonString:spider\", \"safeJson" +
            "String:jarCache\", \"safeJsonString:danmaku\", \"safeJsonString:wallpaper\", \"safeJsonString:logo\", \"safeJsonInt:se" +
            "archable\", \"safeJsonInt:quickSearch\", \"safeJsonInt:push\", \"safeJsonInt:indexs\", \"safeJsonInt:changeable\", \"saf" +
            "eJsonInt:filterable\", \"safeJsonString:playUrl\", \"safeJsonString:ext\", \"safeJsonString:jar\", \"safeJsonInt:playe" +
            "rType\", \"safeJsonStringList:categories\", \"safeJsonInt:timeout\", \"safeJsonString:click\", \"safeJsonString:style\"" +
            ", \"safeJsonString:category\", \"safeJsonString:genre\", \"safeJsonInt:hide\", \"safeJsonString:header\", \"safeJsonStr" +
            "ingList:flags\"], \"hawkCalls\": [\"put:live_group_list\", \"get:home_api\", \"put:home_api\", \"get:api_url\", \"get:live" +
            "_api_url\", \"get:live_api_history\", \"put:doh_json\"], \"hawkStore\": {\"doh_json\": \"\", \"home_api\": \"a\", \"live_group" +
            "_list\": \"[]\"}, \"logCalls\": [\"i:echo-load-config_live\", \"i:echo-api-config-----------load\"], \"okGoCalls\": [\"set" +
            "ProxyList:null\", \"setDnsList\"], \"proxyRuleCalls\": [], \"rulerCalls\": [\"clearRule\", \"addHostRule:h1:[r1,r2]\", \"a" +
            "ddHostFilter:h1:[f1]\", \"addHostRule:h2:[a1,n1,a2]\", \"addHostRegex:h2:[]\", \"addHostRule:h3:[a1,n1,a2]\", \"addHos" +
            "tRegex:h3:[]\", \"addHostScript:h4:[s1,s2]\"], \"state\": {\"configLivesIsNull\": true, \"danmaku\": \"\", \"defaultParse\"" +
            ": null, \"homeKey\": \"a\", \"jarCache\": \"true\", \"liveGroupRows\": [[], [\"默认\", \"16:9\", \"4:3\", \"填充\", \"原始\", \"裁剪\"], [\"i" +
            "jk硬解\", \"ijk软解\", \"exo\"], [\"5s\", \"10s\", \"15s\", \"20s\", \"25s\", \"30s\"], [\"显示时间\", \"显示网速\", \"换台反转\", \"跨选分类\"], [], []], " +
            "\"liveGroups\": 7, \"logo\": \"\", \"myHosts\": {}, \"parseBeans\": [], \"sourceBeans\": [{\"api\": \"http://a\", \"categories\"" +
            ": [], \"category\": \"\", \"changeable\": 1, \"click\": \"\", \"ext\": \"\", \"filterable\": 1, \"genre\": \"\", \"header\": \"\", \"hi" +
            "de\": 0, \"indexs\": 0, \"jar\": \"\", \"key\": \"a\", \"name\": \"a\", \"playerType\": -1, \"playerUrl\": \"\", \"push\": 0, \"quickS" +
            "earch\": 1, \"searchable\": 1, \"style\": \"\", \"timeout\": 0, \"type\": 3}], \"sourceKeys\": [\"a\"], \"spider\": \"\", \"vipPar" +
            "seFlags\": [], \"wallpaper\": \"\"}, \"webSniffCalls\": [\"load:3:null\"]}}";

    private static final String[] TARGET_CLASSES = {
            "com.github.tvbox.osc.api.ApiConfig",
    };
    private static final String[] LIBRARY_CLASSES = {
            "com.google.gson.Gson",
            "com.google.gson.JsonParser",
            "com.google.gson.JsonObject",
            "com.google.gson.JsonArray",
            "com.google.gson.JsonElement",
    };
    private static final String[] CORE_CLASSES = {
            "com.github.tvbox.osc.bean.LiveChannelGroup",
    };
    private static final String[] SHADOWED_CLASSES = {
            "com.github.tvbox.osc.util.WebSniffRules",
            "com.github.tvbox.osc.util.VideoParseRuler",
            "com.github.tvbox.osc.util.OkGoHelper",
            "com.github.tvbox.osc.util.DefaultConfig",
            "com.github.tvbox.osc.util.AdBlocker",
            "com.github.tvbox.osc.bean.ProxyRule",
            "com.github.tvbox.osc.bean.ParseBean",
            "com.github.tvbox.osc.bean.LiveSettingGroup",
            "com.github.tvbox.osc.bean.LiveSettingItem",
            "com.github.tvbox.osc.bean.IJKCode",
            "com.github.tvbox.osc.bean.SourceBean",
            "com.github.tvbox.osc.util.MD5",
            "com.github.tvbox.osc.util.LOG",
            "com.github.tvbox.osc.viewmodel.SourceViewModel",
            "com.orhanobut.hawk.Hawk",
            "android.os.Handler",
            "android.os.Looper",
            "android.text.TextUtils",
    };

    public static void main(String[] args) throws Exception {
        if (args.length == 2 && "--emit-fixtures".equals(args[0])) {
            Files.write(Paths.get(args[1]), fixtures().toString().getBytes(StandardCharsets.UTF_8));
            System.exit(0);
        }
        if (args.length < 6) {
            throw new IllegalArgumentException(
                    "usage: ApiConfigMaterializeHarness <fixtures.json> <observations.json>"
                            + " <source.jar> <library.jar> <core.jar> <origins.json>");
        }
        Path fixturePath = Paths.get(args[0]);
        Path outputPath = Paths.get(args[1]);
        JsonObject origins = verifyOrigins(Paths.get(args[2]).toRealPath(),
                Paths.get(args[3]).toRealPath(), Paths.get(args[4]).toRealPath());
        Files.write(Paths.get(args[5]), origins.toString().getBytes(StandardCharsets.UTF_8));
        String raw = new String(Files.readAllBytes(fixturePath), StandardCharsets.UTF_8);
        JsonArray cases = JsonParser.parseString(raw).getAsJsonArray();
        JsonArray out = new JsonArray();
        List<String> failures = new ArrayList<String>();
        for (JsonElement element : cases) {
            JsonObject testCase = element.getAsJsonObject();
            JsonObject observation = runCase(testCase);
            out.add(observation);
            verifyExpectations(testCase, observation, failures);
        }
        Files.write(outputPath, out.toString().getBytes(StandardCharsets.UTF_8));
        for (String line : failures) System.err.println("FAIL " + line);
        System.err.println("cases=" + out.size() + " failures=" + failures.size());
        System.exit(failures.isEmpty() ? 0 : 1);
    }

    // ---- origin proof ----

    private static JsonObject verifyOrigins(Path expectedSource, Path expectedLibrary,
                                            Path expectedCore) throws Exception {
        ClassLoader loader = ApiConfigMaterializeHarness.class.getClassLoader();
        JsonObject origins = new JsonObject();
        for (String name : TARGET_CLASSES) checkOrigin(name, expectedSource, loader, origins);
        for (String name : LIBRARY_CLASSES) checkOrigin(name, expectedLibrary, loader, origins);
        for (String name : CORE_CLASSES) checkOrigin(name, expectedCore, loader, origins);
        Path harnessHome = codeSource(ApiConfigMaterializeHarness.class.getName(), loader);
        if (!Files.isDirectory(harnessHome)) {
            throw new AssertionError("Harness classes do not load from a directory: " + harnessHome);
        }
        if (harnessHome.equals(expectedSource) || harnessHome.equals(expectedLibrary)
                || harnessHome.equals(expectedCore)) {
            throw new AssertionError("Harness classes resolve into a dependency JAR");
        }
        JsonObject harnessOrigins = new JsonObject();
        for (String name : SHADOWED_CLASSES) {
            Path location = codeSource(name, loader);
            if (!location.equals(harnessHome)) {
                throw new AssertionError("Double did not shadow its JAR for " + name + ": "
                        + location);
            }
            harnessOrigins.addProperty(name, location.toString());
        }
        JsonObject report = new JsonObject();
        report.addProperty("targetOriginsVerified", true);
        report.addProperty("libraryOriginVerified", true);
        report.addProperty("coreOriginVerified", true);
        report.addProperty("harnessOriginVerified", true);
        report.addProperty("expectedSourceJar", expectedSource.toString());
        report.addProperty("expectedLibraryJar", expectedLibrary.toString());
        report.addProperty("expectedCoreJar", expectedCore.toString());
        report.addProperty("harnessClassDir", harnessHome.toString());
        report.add("origins", origins);
        report.add("harnessOrigins", harnessOrigins);
        return report;
    }

    private static void checkOrigin(String name, Path expected, ClassLoader loader,
                                    JsonObject origins) throws Exception {
        Path actual = codeSource(name, loader);
        if (!expected.equals(actual)) {
            throw new AssertionError("Wrong CodeSource for " + name + ": " + actual
                    + " expected " + expected);
        }
        origins.addProperty(name, actual.toString());
    }

    private static Path codeSource(String name, ClassLoader loader) throws Exception {
        Class<?> type = Class.forName(name, false, loader);
        if (type.getClassLoader() != loader) {
            throw new AssertionError("Unexpected class loader for " + name);
        }
        if (type.getProtectionDomain() == null || type.getProtectionDomain().getCodeSource() == null) {
            throw new AssertionError("Missing CodeSource for " + name);
        }
        URL location = type.getProtectionDomain().getCodeSource().getLocation();
        return Paths.get(location.toURI()).toRealPath();
    }

    // ---- one case ----

    private static JsonObject runCase(JsonObject testCase) {
        JsonObject observation = new JsonObject();
        observation.addProperty("name", string(testCase, "name"));
        observation.addProperty("entry", string(testCase, "entry"));
        try {
            dispatch(testCase, observation);
        } catch (Throwable failure) {
            observation.addProperty("exception", describe(failure));
        }
        return observation;
    }

    private static void resetState() {
        Hawk.reset();
        MD5.reset();
        LOG.reset();
        AdBlocker.reset();
        SourceViewModel.reset();
        DefaultConfig.reset();
        ProxyRule.reset();
        OkGoHelper.reset();
        VideoParseRuler.reset();
        WebSniffRules.reset();
        ApiConfig.instance = null;
    }

    private static void prefill(JsonObject testCase) {
        if (testCase.has("hawkStore") && testCase.get("hawkStore").isJsonObject()) {
            for (Map.Entry<String, JsonElement> entry
                    : testCase.getAsJsonObject("hawkStore").entrySet()) {
                Hawk.store.put(entry.getKey(), entry.getValue().isJsonNull()
                        ? null : entry.getValue().getAsString());
            }
        }
        if (testCase.has("adHosts")) {
            for (JsonElement item : testCase.getAsJsonArray("adHosts")) {
                AdBlocker.hosts.add(item.getAsString());
            }
        }
    }

    private static void dispatch(JsonObject testCase, JsonObject observation) {
        String entry = string(testCase, "entry");
        resetState();
        prefill(testCase);
        if ("loadDefaultConfig".equals(entry)) {
            // The constructor already ran the first load; replay it and show both states.
            ApiConfig config = new ApiConfig();
            observation.add("firstRun", dumpIjk(config));
            observation.add("firstLog", strings(LOG.calls));
            observation.add("firstAds", strings(AdBlocker.hosts));
            config.loadDefaultConfig();
            observation.add("secondRun", dumpIjk(config));
            observation.add("secondLog", strings(LOG.calls));
            observation.add("secondAds", strings(AdBlocker.hosts));
            return;
        }
        ApiConfig config = new ApiConfig();
        ApiConfig.instance = config;
        LOG.calls.clear();
        DefaultConfig.reset();
        ProxyRule.reset();
        OkGoHelper.reset();
        VideoParseRuler.reset();
        WebSniffRules.reset();
        Hawk.calls.clear();
        config.parseJson(string(testCase, "url"), string(testCase, "body"));
        observation.add("state", dumpState(config));
        observation.add("hawkCalls", strings(Hawk.calls));
        observation.add("hawkStore", dumpHawkStore());
        observation.add("logCalls", strings(LOG.calls));
        observation.add("defaultConfigCalls", strings(DefaultConfig.calls));
        observation.add("rulerCalls", strings(VideoParseRuler.calls));
        observation.add("webSniffCalls", strings(WebSniffRules.calls));
        observation.add("okGoCalls", strings(OkGoHelper.calls));
        observation.add("proxyRuleCalls", strings(ProxyRule.calls));
        observation.add("ads", strings(AdBlocker.hosts));
    }

    // ---- observation helpers ----

    private static JsonObject dumpIjk(ApiConfig config) {
        JsonObject out = new JsonObject();
        if (config.ijkCodes == null) {
            out.add("codes", null);
            return out;
        }
        JsonArray codes = new JsonArray();
        for (Object item : config.ijkCodes) {
            IJKCode code = (IJKCode) item;
            JsonObject row = new JsonObject();
            row.addProperty("name", code.getName());
            row.addProperty("selected", code.selected);
            row.addProperty("options", code.getOption() == null ? -1 : code.getOption().size());
            codes.add(row);
        }
        out.add("codes", codes);
        return out;
    }

    private static JsonObject dumpState(ApiConfig config) {
        JsonObject state = new JsonObject();
        state.addProperty("spider", config.spider);
        state.addProperty("jarCache", ApiConfig.jarCache);
        state.addProperty("danmaku", config.danmaku);
        state.addProperty("wallpaper", config.wallpaper);
        state.addProperty("logo", config.logo);
        state.addProperty("configLivesIsNull", config.configLives == null);
        JsonArray keys = new JsonArray();
        for (Object key : config.sourceBeanList.keySet()) keys.add(String.valueOf(key));
        state.add("sourceKeys", keys);
        JsonArray beans = new JsonArray();
        for (Object value : config.sourceBeanList.values()) beans.add(dumpBean((SourceBean) value));
        state.add("sourceBeans", beans);
        state.addProperty("homeKey", config.mHomeSource == null ? null : config.mHomeSource.getKey());
        JsonArray flags = new JsonArray();
        if (config.vipParseFlags != null) {
            for (Object flag : config.vipParseFlags) flags.add(String.valueOf(flag));
        }
        state.add("vipParseFlags", flags);
        JsonArray parses = new JsonArray();
        for (Object item : config.parseBeanList) {
            ParseBean bean = (ParseBean) item;
            JsonObject row = new JsonObject();
            row.addProperty("name", bean.getName());
            row.addProperty("url", bean.getUrl());
            row.addProperty("click", bean.getClick());
            row.addProperty("ext", bean.getExt());
            row.addProperty("type", bean.getType());
            row.addProperty("isDefault", bean.isDefault);
            parses.add(row);
        }
        state.add("parseBeans", parses);
        state.addProperty("defaultParse", config.mDefaultParse == null
                ? null : config.mDefaultParse.getName());
        JsonObject hosts = new JsonObject();
        if (config.myHosts != null) {
            for (Object key : config.myHosts.keySet()) {
                hosts.addProperty(String.valueOf(key), String.valueOf(config.myHosts.get(key)));
            }
        }
        state.add("myHosts", hosts);
        state.addProperty("liveGroups", config.liveSettingGroupList.size());
        JsonArray liveNames = new JsonArray();
        for (Object item : config.liveSettingGroupList) {
            LiveSettingGroup group = (LiveSettingGroup) item;
            JsonArray rows = new JsonArray();
            for (Object row : group.items) rows.add(((LiveSettingItem) row).name);
            liveNames.add(rows);
        }
        state.add("liveGroupRows", liveNames);
        return state;
    }

    private static JsonObject dumpBean(SourceBean bean) {
        JsonObject out = new JsonObject();
        out.addProperty("key", bean.getKey());
        out.addProperty("name", bean.getName());
        out.addProperty("type", bean.getType());
        out.addProperty("api", bean.getApi());
        out.addProperty("playerType", bean.playerType);
        out.addProperty("push", bean.push);
        out.addProperty("searchable", bean.searchable);
        out.addProperty("quickSearch", bean.quickSearch);
        out.addProperty("indexs", bean.indexs);
        out.addProperty("changeable", bean.changeable);
        out.addProperty("filterable", bean.filterable);
        out.addProperty("hide", bean.getHide());
        out.addProperty("timeout", bean.timeout);
        out.addProperty("playerUrl", bean.getPlayerUrl());
        out.addProperty("ext", bean.getExt());
        out.addProperty("jar", bean.getJar());
        out.addProperty("click", bean.getClickSelector());
        out.addProperty("style", bean.getStyle());
        out.addProperty("category", bean.getCategory());
        out.addProperty("genre", bean.getGenre());
        out.addProperty("header", bean.getHeader());
        JsonArray categories = new JsonArray();
        if (bean.getCategories() != null) {
            for (Object item : bean.getCategories()) categories.add(String.valueOf(item));
        }
        out.add("categories", categories);
        return out;
    }

    private static JsonObject dumpHawkStore() {
        JsonObject store = new JsonObject();
        for (Object keyObj : Hawk.store.keySet()) {
            String key = (String) keyObj;
            Object value = Hawk.store.get(key);
            if (value == null) {
                store.add(key, null);
            } else if (value instanceof List) {
                JsonArray list = new JsonArray();
                for (Object item : (List) value) list.add(String.valueOf(item));
                store.add(key, list);
            } else {
                store.addProperty(key, String.valueOf(value));
            }
        }
        return store;
    }

    private static JsonArray strings(List<String> values) {
        JsonArray out = new JsonArray();
        for (String value : values) out.add(value);
        return out;
    }

    private static String describe(Throwable failure) {
        Throwable root = failure;
        while (root.getCause() != null && root.getCause() != root) root = root.getCause();
        return failure.getClass().getName() + ": " + failure.getMessage()
                + " (root " + root.getClass().getName() + ": " + root.getMessage() + ")";
    }

    private static String string(JsonObject object, String key) {
        if (!object.has(key) || object.get(key).isJsonNull()) return null;
        return object.get(key).getAsString();
    }

    // ---- fixtures ----

    static JsonArray fixtures() {
        JsonArray cases = new JsonArray();
        JsonObject load = new JsonObject();
        load.addProperty("name", "loadDefaultConfig-fresh");
        load.addProperty("entry", "loadDefaultConfig");
        load.add("expect", new JsonObject());
        cases.add(load);

        JsonObject withCodec = new JsonObject();
        withCodec.addProperty("name", "loadDefaultConfig-codec-soft");
        withCodec.addProperty("entry", "loadDefaultConfig");
        JsonObject store = new JsonObject();
        store.addProperty("ijk_codec", "软解码");
        withCodec.add("hawkStore", store);
        withCodec.add("expect", new JsonObject());
        cases.add(withCodec);

        JsonObject prefilled = new JsonObject();
        prefilled.addProperty("name", "loadDefaultConfig-ads-prefilled");
        prefilled.addProperty("entry", "loadDefaultConfig");
        JsonArray ads = new JsonArray();
        ads.add("existing.example");
        prefilled.add("adHosts", ads);
        prefilled.add("expect", new JsonObject());
        cases.add(prefilled);

        cases.add(parseCase("parseJson-minimal", "http://cfg/api.json",
                "{\"sites\":[{\"key\":\"a\",\"type\":3,\"api\":\"http://a\"}]}", null));
        cases.add(parseCase("parseJson-full", "http://cfg/api.json",
                "{\"spider\":\"sp\",\"jarCache\":\"false\",\"danmaku\":\"dm\","
                + "\"wallpaper\":\"wp\",\"logo\":\"lg\",\"flags\":[\"flag1\",\"flag2\"],"
                + "\"sites\":[{\"key\":\"a\",\"name\":\"A\",\"type\":3,\"api\":\"http://a\","
                + "\"searchable\":0,\"quickSearch\":0,\"push\":2,\"indexs\":4,"
                + "\"changeable\":0,\"filterable\":0,\"playUrl\":\"pu\",\"ext\":\"ext\","
                + "\"jar\":\"jar\",\"playerType\":1,\"categories\":[\"c1\",\"c2\"],"
                + "\"timeout\":30,\"click\":\"clk\",\"style\":\"st\",\"category\":\"cat\","
                + "\"genre\":\"gn\",\"hide\":1,\"header\":\"hdr\"}]}", null));
        cases.add(parseCase("parseJson-home-hide", "http://cfg/api.json",
                "{\"sites\":[{\"key\":\"first\",\"name\":\"F\",\"type\":3,\"api\":\"http://f\","
                + "\"hide\":1},{\"key\":\"second\",\"name\":\"S\",\"type\":3,"
                + "\"api\":\"http://s\",\"hide\":0},{\"key\":\"third\",\"name\":\"T\","
                + "\"type\":3,\"api\":\"http://t\",\"hide\":1}]}", null));
        cases.add(parseCase("parseJson-incomplete-site", "http://cfg/api.json",
                "{\"sites\":[{\"key\":\"bad\",\"api\":\"http://bad\"},"
                + "{\"key\":\"good\",\"type\":3,\"api\":\"http://good\"}]}", null));
        cases.add(parseCase("parseJson-py-filterable", "http://cfg/api.json",
                "{\"sites\":[{\"key\":\"py_x\",\"type\":3,\"api\":\"http://py\"}]}", null));
        cases.add(parseCase("parseJson-parses", "http://cfg/api.json",
                "{\"sites\":[{\"key\":\"a\",\"type\":3,\"api\":\"http://a\"}],"
                + "\"parses\":[{\"name\":\"P1\",\"url\":\"http://p1\",\"type\":1,"
                + "\"click\":\"c1\",\"ext\":{\"k\":\"v\"}},"
                + "{\"name\":\"P2\",\"url\":\"http://p2\"}]}", null));
        cases.add(parseCase("parseJson-parses-default", "http://cfg/api.json",
                "{\"sites\":[{\"key\":\"a\",\"type\":3,\"api\":\"http://a\"}],"
                + "\"parses\":[{\"name\":\"P1\",\"url\":\"http://p1\"},"
                + "{\"name\":\"P2\",\"url\":\"http://p2\"}]}",
                "{\"parse_default\":\"P2\"}"));
        cases.add(parseCase("parseJson-host-api", "http://cfg/api.json",
                "{\"sites\":[{\"key\":\"a\",\"type\":3,\"api\":\"http://a\"}],"
                + "\"hosts\":[\"h1=v1\",\"h2=v2\",\"broken\"]}", null));
        cases.add(parseCase("parseJson-doh", "http://cfg/api.json",
                "{\"sites\":[{\"key\":\"a\",\"type\":3,\"api\":\"http://a\"}],"
                + "\"doh\":[\"https://dns.example/q\"]}", null));
        cases.add(parseCase("parseJson-doh-same", "http://cfg/api.json",
                "{\"sites\":[{\"key\":\"a\",\"type\":3,\"api\":\"http://a\"}],"
                + "\"doh\":[\"https://dns.example/q\"]}", "{\"doh_json\":\"[\\\"https://dns.example/q\\\"]\"}"));
        cases.add(parseCase("parseJson-ads", "http://cfg/api.json",
                "{\"sites\":[{\"key\":\"a\",\"type\":3,\"api\":\"http://a\"}],"
                + "\"ads\":[\"ad1.example\",\"ad2.example\"]}", null));
        cases.add(parseCase("parseJson-rules", "http://cfg/api.json",
                "{\"sites\":[{\"key\":\"a\",\"type\":3,\"api\":\"http://a\"}],"
                + "\"rules\":[{\"host\":\"h1\",\"rule\":[\"r1\",\"r2\"],"
                + "\"filter\":[\"f1\"]},"
                + "{\"hosts\":[\"h2\",\"h3\"],\"regex\":[\"a1\",\"n1\",\"a2\"]},"
                + "{\"hosts\":[\"h4\"],\"script\":[\"s1\",\"s2\"]}]}", null));
        cases.add(parseCase("parseJson-live-skip", "http://cfg/api.json",
                "{\"sites\":[{\"key\":\"a\",\"type\":3,\"api\":\"http://a\"}]}",
                "{\"live_api_url\":\"http://cfg/api.json\"}"));
        JsonObject expected = JsonParser.parseString(EXPECTATIONS).getAsJsonObject();
        for (JsonElement element : cases) {
            JsonObject row = element.getAsJsonObject();
            JsonElement frozen = expected.get(row.get("name").getAsString());
            if (frozen != null) row.add("expect", frozen);
        }
        return cases;
    }

    private static JsonObject parseCase(String name, String url, String body, String rawHawk) {
        JsonObject row = new JsonObject();
        row.addProperty("name", name);
        row.addProperty("entry", "parseJson");
        row.addProperty("url", url);
        row.addProperty("body", body);
        if (rawHawk != null) {
            row.add("hawkStore", JsonParser.parseString(rawHawk));
        }
        row.add("expect", new JsonObject());
        return row;
    }

    // ---- expectations ----

    private static void verifyExpectations(JsonObject testCase, JsonObject observation,
                                           List<String> failures) {
        JsonObject expect = testCase.has("expect") && testCase.get("expect").isJsonObject()
                ? testCase.getAsJsonObject("expect") : new JsonObject();
        for (Map.Entry<String, JsonElement> entry : expect.entrySet()) {
            compare(testCase.get("name").getAsString(), entry.getKey(), entry.getValue(),
                    observation, failures);
        }
    }

    private static void compare(String caseName, String path, JsonElement expected,
                                JsonElement actual, List<String> failures) {
        JsonElement observed = read(actual, path);
        boolean matches;
        if (expected == null || observed == null) {
            matches = expected == observed;
        } else {
            matches = canonical(expected).equals(canonical(observed));
        }
        if (!matches) {
            failures.add(caseName + " " + path + " expected " + expected + " but was " + observed);
        }
    }

    /** Key-order-insensitive rendering: Gson keeps insertion order, the contract does not. */
    private static String canonical(JsonElement value) {
        if (value == null || value.isJsonNull()) return "null";
        if (value.isJsonObject()) {
            List<String> keys = new ArrayList<String>();
            for (Map.Entry<String, JsonElement> entry : value.getAsJsonObject().entrySet()) {
                keys.add(entry.getKey());
            }
            java.util.Collections.sort(keys);
            StringBuilder out = new StringBuilder("{");
            for (int i = 0; i < keys.size(); i++) {
                if (i > 0) out.append(',');
                out.append(new com.google.gson.JsonPrimitive(keys.get(i)).toString());
                out.append(':').append(canonical(value.getAsJsonObject().get(keys.get(i))));
            }
            return out.append('}').toString();
        }
        if (value.isJsonArray()) {
            StringBuilder out = new StringBuilder("[");
            boolean first = true;
            for (JsonElement item : value.getAsJsonArray()) {
                if (!first) out.append(',');
                first = false;
                out.append(canonical(item));
            }
            return out.append(']').toString();
        }
        return value.toString();
    }

    private static JsonElement read(JsonElement value, String path) {
        JsonElement current = value;
        for (String part : path.split("\\.")) {
            if (current == null || !current.isJsonObject()) return null;
            current = current.getAsJsonObject().get(part);
        }
        return current;
    }

    private static Map<String, Object> emptyMap() {
        return new LinkedHashMap<String, Object>();
    }
}