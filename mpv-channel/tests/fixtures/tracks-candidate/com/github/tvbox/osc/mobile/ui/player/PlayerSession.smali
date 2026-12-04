.class public final Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;
.super Ljava/lang/Object;
.source "SourceFile"


# annotations
.annotation system Ldalvik/annotation/MemberClasses;
    value = {
        Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$LyricLine;,
        Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$WhenMappings;
    }
.end annotation


# static fields
.field public static final $stable:I = 0x8


# instance fields
.field private activeRender:I

.field private final appContext:Landroid/content/Context;

.field private final audioDecode$delegate:Landroidx/compose/runtime/MutableIntState;

.field private final audioOnly$delegate:Landroidx/compose/runtime/MutableState;

.field private autoMatchKey:Ljava/lang/String;

.field private final backgroundPlayback$delegate:Landroidx/compose/runtime/MutableState;

.field private final boostActive$delegate:Landroidx/compose/runtime/MutableState;

.field private final bottomProgress$delegate:Landroidx/compose/runtime/MutableIntState;

.field private boundSubtitlePlayer:Ljava/lang/Object;

.field private final buffered$delegate:Landroidx/compose/runtime/MutableIntState;

.field private final canReparse$delegate:Landroidx/compose/runtime/MutableState;

.field private final currentLyric$delegate:Landroidx/compose/runtime/MutableState;

.field private final danmakuAlpha$delegate:Landroidx/compose/runtime/MutableFloatState;

.field private final danmakuLines$delegate:Landroidx/compose/runtime/MutableIntState;

.field private final danmakuMargin$delegate:Landroidx/compose/runtime/MutableIntState;

.field private final danmakuOffsetMs$delegate:Landroidx/compose/runtime/MutableLongState;

.field private final danmakuOn$delegate:Landroidx/compose/runtime/MutableState;

.field private final danmakuScale$delegate:Landroidx/compose/runtime/MutableFloatState;

.field private final danmakuSpeed$delegate:Landroidx/compose/runtime/MutableFloatState;

.field private final danmakuStroke$delegate:Landroidx/compose/runtime/MutableIntState;

.field private final danmakuView:Landroid/view/View;

.field private danmuController:Lcom/github/tvbox/osc/player/danmu/DanmuController;

.field private final discChapters$delegate:Landroidx/compose/runtime/MutableState;

.field private final discEditions$delegate:Landroidx/compose/runtime/MutableState;

.field private final dolbyVisionOutput$delegate:Landroidx/compose/runtime/MutableIntState;

.field private final duration$delegate:Landroidx/compose/runtime/MutableLongState;

.field private final engine$delegate:Landroidx/compose/runtime/MutableIntState;

.field private final episodeTitle$delegate:Landroidx/compose/runtime/MutableState;

.field private final errorWatchdog:Ljava/lang/Runnable;

.field private final exoSubtitleView:Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;

.field private final flipY$delegate:Landroidx/compose/runtime/MutableState;

.field private final frameDanmaku:Z

.field private final hasDanmaku$delegate:Landroidx/compose/runtime/MutableState;

.field private final host:Landroid/widget/FrameLayout;

.field private introApplied:Z

.field private final ioScope:Lkotlinx/coroutines/CoroutineScope;

.field private lastAutoMatchToastKey:Ljava/lang/String;

.field private liveRecoveryAttempted:Z

.field private final longPressSpeed$delegate:Landroidx/compose/runtime/MutableFloatState;

.field private lyricLines:Ljava/util/List;
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "Ljava/util/List<",
            "Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$LyricLine;",
            ">;"
        }
    .end annotation
.end field

.field private final main:Landroid/os/Handler;

.field private mediaHistoryApi:Ljava/lang/String;

.field private final mediaPoster$delegate:Landroidx/compose/runtime/MutableState;

.field private final message$delegate:Landroidx/compose/runtime/MutableState;

.field private meteredHinted:Z

.field private final mirrored$delegate:Landroidx/compose/runtime/MutableState;

.field private final muted$delegate:Landroidx/compose/runtime/MutableState;

.field private final nextLyric$delegate:Landroidx/compose/runtime/MutableState;

.field private final noisyReceiver:Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$noisyReceiver$1;

.field private onCompleted:Lkotlin/jvm/functions/Function0;
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "Lkotlin/jvm/functions/Function0<",
            "Lkotlin/Unit;",
            ">;"
        }
    .end annotation
.end field

.field private onHistoryProgress:Lkotlin/jvm/functions/Function3;
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "Lkotlin/jvm/functions/Function3<",
            "-",
            "Ljava/lang/String;",
            "-",
            "Ljava/lang/Long;",
            "-",
            "Ljava/lang/Long;",
            "Lkotlin/Unit;",
            ">;"
        }
    .end annotation
.end field

.field private onRefreshLive:Lkotlin/jvm/functions/Function1;
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "Lkotlin/jvm/functions/Function1<",
            "-",
            "Lcom/github/tvbox/osc/mobile/data/PlayRequest;",
            "Ljava/lang/Boolean;",
            ">;"
        }
    .end annotation
.end field

.field private final osdFontSize$delegate:Landroidx/compose/runtime/MutableIntState;

.field private final osdProgress$delegate:Landroidx/compose/runtime/MutableState;

.field private final osdSpeed$delegate:Landroidx/compose/runtime/MutableState;

.field private final osdTime$delegate:Landroidx/compose/runtime/MutableState;

.field private final osdTitle$delegate:Landroidx/compose/runtime/MutableState;

.field private outroStopped:Z

.field private final parseFrom$delegate:Landroidx/compose/runtime/MutableState;

.field private pauseOnPrepared:Z

.field private pausedByBackground:Z

.field private pendingLiveRefresh:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

.field private final mpvTracksRevision$delegate:Landroidx/compose/runtime/MutableIntState;

.field private final playState$delegate:Landroidx/compose/runtime/MutableIntState;

.field private final playToken$delegate:Landroidx/compose/runtime/MutableIntState;

.field private final playing$delegate:Landroidx/compose/runtime/MutableState;

.field private final position$delegate:Landroidx/compose/runtime/MutableLongState;

.field private final progress:Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$progress$1;

.field private final reparseBusy$delegate:Landroidx/compose/runtime/MutableState;

.field private final repeat$delegate:Landroidx/compose/runtime/MutableState;

.field private request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

.field private resumePosition:J

.field private final scale$delegate:Landroidx/compose/runtime/MutableIntState;

.field private final singer$delegate:Landroidx/compose/runtime/MutableState;

.field private final skipIntro$delegate:Landroidx/compose/runtime/MutableIntState;

.field private final skipOutro$delegate:Landroidx/compose/runtime/MutableIntState;

.field private final sleepMinutes$delegate:Landroidx/compose/runtime/MutableIntState;

.field private sleepTask:Ljava/lang/Runnable;

.field private final speed$delegate:Landroidx/compose/runtime/MutableFloatState;

.field private final subtitleColor$delegate:Landroidx/compose/runtime/MutableIntState;

.field private subtitleColorValue:I

.field private final subtitleDelay$delegate:Landroidx/compose/runtime/MutableLongState;

.field private subtitleGeneration:I

.field private final subtitleOffsetPercent$delegate:Landroidx/compose/runtime/MutableIntState;

.field private final subtitleOn$delegate:Landroidx/compose/runtime/MutableState;

.field private final subtitlePosition$delegate:Landroidx/compose/runtime/MutableIntState;

.field private final subtitleSize$delegate:Landroidx/compose/runtime/MutableIntState;

.field private final subtitleStroke$delegate:Landroidx/compose/runtime/MutableState;

.field private final subtitleView:Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;

.field private final tcpSpeed$delegate:Landroidx/compose/runtime/MutableLongState;

.field private final ticker:Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$ticker$1;

.field private final title$delegate:Landroidx/compose/runtime/MutableState;

.field private final videoAspect$delegate:Landroidx/compose/runtime/MutableFloatState;

.field private final videoDecode$delegate:Landroidx/compose/runtime/MutableIntState;

.field private final videoSizeText$delegate:Landroidx/compose/runtime/MutableState;

.field private final videoView:Lcom/github/tvbox/osc/player/MyVideoView;

.field private watchTimeActive:Z

.field private final watchTimer:Lcom/github/tvbox/osc/mobile/ui/player/PlaybackWatchTimer;

.field private wsDanmaku:Lcom/github/tvbox/osc/mobile/ui/player/WsDanmakuService;


# direct methods
.method public static synthetic $r8$lambda$-mHu4n7flmV34b9Q3szKyOKWa98(ILcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Ljava/util/List;)V
    .registers 3

    .line 0
    invoke-static {p0, p1, p2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->bindSubtitle$lambda$1$0(ILcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Ljava/util/List;)V

    return-void
.end method

.method public static $r8$lambda$0QPneMh4MJtnxH3nB7-dT3v8rXE(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Lxyz/doikki/videoplayer/player/AbstractPlayer;J)V
    .registers 7

    const/4 v0, 0x2

    const/4 v1, 0x0

    const/4 v2, 0x0

    .line 804
    invoke-static {p0, v2, v2, v0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->updateWatchTime$default(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;ZZILjava/lang/Object;)V

    .line 805
    invoke-virtual {p1, p2, p3}, Lxyz/doikki/videoplayer/player/AbstractPlayer;->seekTo(J)V

    .line 806
    invoke-virtual {p1}, Lxyz/doikki/videoplayer/player/AbstractPlayer;->start()V

    return-void
.end method

.method public static synthetic $r8$lambda$A51S7R6vxk80A_nkRvZJ4ltn7O0(Ljava/lang/String;Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V
    .registers 2

    .line 0
    invoke-static {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->bindSubtitle$lambda$0$0(Ljava/lang/String;Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V

    return-void
.end method

.method public static $r8$lambda$As86Td5PIk6k5OaWzXAKgqK-Hpk(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Lcom/github/tvbox/osc/mobile/data/PlayRequest;)Lkotlin/Unit;
    .registers 3

    .line 559
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    if-ne v0, p1, :cond_8

    const/4 v0, 0x1

    invoke-virtual {p0, p1, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->autoMatchDanmaku(Lcom/github/tvbox/osc/mobile/data/PlayRequest;Z)V

    .line 560
    :cond_8
    sget-object p0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    return-object p0
.end method

.method public static $r8$lambda$ChHFuDIG-Th6hEjSK60r345eolA(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Ljava/lang/String;IIF)Lkotlin/Unit;
    .registers 5

    .line 0
    invoke-virtual {p1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    .line 676
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmuController:Lcom/github/tvbox/osc/player/danmu/DanmuController;

    if-eqz p0, :cond_a

    invoke-interface {p0, p1, p2, p3, p4}, Lcom/github/tvbox/osc/player/danmu/DanmuController;->addLiveDanmaku(Ljava/lang/String;IIF)V

    .line 677
    :cond_a
    sget-object p0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    return-object p0
.end method

.method public static $r8$lambda$E7SPjUMWQ4FV0I7GEDKbraRyvwg(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Landroid/graphics/Bitmap;)V
    .registers 5

    .line 1417
    :try_start_0
    sget-object v0, Lkotlin/Result;->Companion:Lkotlin/Result$Companion;

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->saveToGallery(Landroid/graphics/Bitmap;)Z

    move-result v0

    invoke-static {v0}, Ljava/lang/Boolean;->valueOf(Z)Ljava/lang/Boolean;

    move-result-object v0

    invoke-static {v0}, Lkotlin/Result;->constructor-impl(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v0
    :try_end_e
    .catchall {:try_start_0 .. :try_end_e} :catchall_f

    goto :goto_1a

    :catchall_f
    move-exception v0

    sget-object v1, Lkotlin/Result;->Companion:Lkotlin/Result$Companion;

    invoke-static {v0}, Lkotlin/ResultKt;->createFailure(Ljava/lang/Throwable;)Ljava/lang/Object;

    move-result-object v0

    invoke-static {v0}, Lkotlin/Result;->constructor-impl(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v0

    :goto_1a
    sget-object v1, Ljava/lang/Boolean;->FALSE:Ljava/lang/Boolean;

    invoke-static {v0}, Lkotlin/Result;->isFailure-impl(Ljava/lang/Object;)Z

    move-result v2

    if-eqz v2, :cond_23

    move-object v0, v1

    :cond_23
    check-cast v0, Ljava/lang/Boolean;

    invoke-virtual {v0}, Ljava/lang/Boolean;->booleanValue()Z

    move-result v0

    .line 1418
    invoke-virtual {p1}, Landroid/graphics/Bitmap;->recycle()V

    if-eqz v0, :cond_31

    .line 1419
    const-string p1, "\u622a\u56fe\u5df2\u4fdd\u5b58\u5230\u76f8\u518c"

    goto :goto_33

    :cond_31
    const-string p1, "\u622a\u56fe\u4fdd\u5b58\u5931\u8d25"

    :goto_33
    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setMessage(Ljava/lang/String;)V

    return-void
.end method

.method public static $r8$lambda$F3P9nV8WylndK738hj9SuaLLXAw(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Ljava/lang/String;)V
    .registers 3

    .line 1556
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->appContext:Landroid/content/Context;

    const/4 v0, 0x0

    invoke-static {p0, p1, v0}, Landroid/widget/Toast;->makeText(Landroid/content/Context;Ljava/lang/CharSequence;I)Landroid/widget/Toast;

    move-result-object p0

    invoke-virtual {p0}, Landroid/widget/Toast;->show()V

    return-void
.end method

.method public static $r8$lambda$GW5Zay0c2EW0aHJ0LvlRPl2-xTk(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;ILjava/util/List;)V
    .registers 5

    .line 1309
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->exoSubtitleView:Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;

    new-instance v1, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$6fbb9bd45f48b26214c3fa225e3605fc;

    invoke-direct {v1, p1, p0, p2}, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$6fbb9bd45f48b26214c3fa225e3605fc;-><init>(ILcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Ljava/util/List;)V

    invoke-virtual {v0, v1}, Landroid/view/View;->post(Ljava/lang/Runnable;)Z

    return-void
.end method

.method public static $r8$lambda$M722N17nc3vdDog-tYlVu4yQsyM(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V
    .registers 3

    .line 159
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lxyz/doikki/videoplayer/player/VideoView;->getCurrentPlayState()I

    move-result v0

    const/4 v1, -0x1

    if-ne v0, v1, :cond_26

    .line 161
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    if-eqz v0, :cond_21

    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->isLive()Z

    move-result v0

    const/4 v1, 0x1

    if-ne v0, v1, :cond_21

    iget-boolean v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->liveRecoveryAttempted:Z

    if-nez v0, :cond_21

    .line 162
    iput-boolean v1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->liveRecoveryAttempted:Z

    .line 163
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->refreshLivePlayback()Z

    move-result v0

    if-eqz v0, :cond_21

    goto :goto_26

    .line 165
    :cond_21
    const-string v0, "\u64ad\u653e\u51fa\u9519\uff0c\u6362\u6761\u7ebf\u8def\u6216\u6362\u64ad\u653e\u5185\u6838\u8bd5\u8bd5"

    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setMessage(Ljava/lang/String;)V

    :cond_26
    :goto_26
    return-void
.end method

.method public static $r8$lambda$MSqxEvKv7xe9BvQzdMO2FykjtJ0(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;I)V
    .registers 3

    .line 663
    iget-boolean v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->pauseOnPrepared:Z

    if-nez v0, :cond_5

    goto :goto_19

    .line 664
    :cond_5
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lxyz/doikki/videoplayer/player/VideoView;->isPlaying()Z

    move-result v0

    if-eqz v0, :cond_10

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->finishPrime()V

    .line 665
    :cond_10
    iget-boolean v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->pauseOnPrepared:Z

    if-eqz v0, :cond_19

    add-int/lit8 p1, p1, 0x1

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->primePause(I)V

    :cond_19
    :goto_19
    return-void
.end method

.method public static $r8$lambda$NSm5uKMuJr6DAO8PUjfLD3gYnn0(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)Z
    .registers 1

    .line 678
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmuController:Lcom/github/tvbox/osc/player/danmu/DanmuController;

    if-eqz p0, :cond_6

    const/4 p0, 0x1

    return p0

    :cond_6
    const/4 p0, 0x0

    return p0
.end method

.method public static $r8$lambda$Ul_iHKaJSZlHkJvy4G9bmsw5Rbw(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V
    .registers 2

    .line 1609
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lcom/github/tvbox/osc/player/MyVideoView;->pause()V

    .line 1610
    const-string v0, "\u5b9a\u65f6\u5173\u95ed\uff1a\u5df2\u6682\u505c"

    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setMessage(Ljava/lang/String;)V

    const/4 v0, 0x0

    .line 1611
    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setSleepMinutes(I)V

    return-void
.end method

.method public static $r8$lambda$XBU0gL1Of8KhgQ8IoUOFIdDE4Vc()V
    .registers 0

    .line 0
    return-void
.end method

.method public static $r8$lambda$Z5Oa6WEK6D7wRQn_95-JgXWM1v8(Lcom/github/tvbox/osc/mobile/data/PlayRequest;Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Lcom/github/tvbox/osc/mobile/data/PlayRequest;I)Lkotlin/Unit;
    .registers 4

    .line 562
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getDanmaku()Ljava/lang/String;

    move-result-object p0

    invoke-static {p0}, Lkotlin/text/StringsKt__StringsKt;->isBlank(Ljava/lang/CharSequence;)Z

    move-result p0

    if-nez p0, :cond_12

    iget-object p0, p1, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    if-ne p0, p2, :cond_12

    const/4 p0, 0x1

    .line 563
    invoke-virtual {p1, p3, p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->showLoadedToast(IZ)V

    .line 565
    :cond_12
    sget-object p0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    return-object p0
.end method

.method public static $r8$lambda$ZotQaUoZrVpksJd8noEe4hGPEig(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;I)Lkotlin/Unit;
    .registers 5

    const/4 v0, 0x2

    const/4 v1, 0x0

    const/4 v2, 0x0

    .line 1210
    invoke-static {p0, p1, v2, v0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->showLoadedToast$default(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;IZILjava/lang/Object;)V

    sget-object p0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    return-object p0
.end method

.method public static $r8$lambda$a9ldWkrTLGKg-2m67W1pSwxSeH4(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Z)V
    .registers 2

    .line 366
    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setHasDanmaku(Z)V

    return-void
.end method

.method public static $r8$lambda$c7jyDuOhk7jfKWx16X5njFw-DWw(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;I)Lkotlin/Unit;
    .registers 5

    const/4 v0, 0x2

    const/4 v1, 0x0

    const/4 v2, 0x0

    .line 1084
    invoke-static {p0, p1, v2, v0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->showLoadedToast$default(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;IZILjava/lang/Object;)V

    sget-object p0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    return-object p0
.end method

.method public static $r8$lambda$cEqmHl-ckcVwDrkj5a9STcsTg1k(DLkotlin/text/MatchResult;)Ljava/lang/CharSequence;
    .registers 8

    .line 0
    invoke-virtual {p2}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    .line 1132
    invoke-interface {p2}, Lkotlin/text/MatchResult;->getGroupValues()Ljava/util/List;

    move-result-object p2

    const/4 v0, 0x1

    invoke-interface {p2, v0}, Ljava/util/List;->get(I)Ljava/lang/Object;

    move-result-object p2

    check-cast p2, Ljava/lang/String;

    invoke-static {p2}, Lkotlin/text/StringsKt__StringNumberConversionsJVMKt;->toDoubleOrNull(Ljava/lang/String;)Ljava/lang/Double;

    move-result-object p2

    const-wide/16 v1, 0x0

    if-eqz p2, :cond_1b

    invoke-virtual {p2}, Ljava/lang/Double;->doubleValue()D

    move-result-wide v3

    goto :goto_1c

    :cond_1b
    move-wide v3, v1

    :goto_1c
    add-double/2addr v3, p0

    invoke-static {v3, v4, v1, v2}, Lkotlin/ranges/RangesKt___RangesKt;->coerceAtLeast(DD)D

    move-result-wide p0

    .line 1133
    invoke-static {p0, p1}, Ljava/lang/Double;->valueOf(D)Ljava/lang/Double;

    move-result-object p0

    filled-new-array {p0}, [Ljava/lang/Object;

    move-result-object p0

    invoke-static {p0, v0}, Ljava/util/Arrays;->copyOf([Ljava/lang/Object;I)[Ljava/lang/Object;

    move-result-object p0

    const-string p1, "%.3f"

    invoke-static {p1, p0}, Ljava/lang/String;->format(Ljava/lang/String;[Ljava/lang/Object;)Ljava/lang/String;

    move-result-object p0

    new-instance p1, Ljava/lang/StringBuilder;

    const-string p2, "<d p=\""

    invoke-direct {p1, p2}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {p1, p0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const-string p0, ","

    invoke-virtual {p1, p0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {p1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p0

    return-object p0
.end method

.method public static $r8$lambda$g9yAhM5WXfY3X608an-NVEe9pKg(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Landroid/graphics/Bitmap;I)V
    .registers 3

    if-nez p2, :cond_6

    .line 1407
    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->saveScreenshot(Landroid/graphics/Bitmap;)V

    return-void

    .line 1409
    :cond_6
    invoke-virtual {p1}, Landroid/graphics/Bitmap;->recycle()V

    .line 1410
    const-string p1, "\u622a\u56fe\u5931\u8d25"

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setMessage(Ljava/lang/String;)V

    return-void
.end method

.method public static synthetic $r8$lambda$hwMop8jG8cAM6_awmMZEAzx1G3w(Ljava/lang/String;Lkotlin/text/MatchResult;)Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$LyricLine;
    .registers 2

    .line 0
    invoke-static {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->parseLrc$lambda$0$0(Ljava/lang/String;Lkotlin/text/MatchResult;)Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$LyricLine;

    move-result-object p0

    return-object p0
.end method

.method public static $r8$lambda$j34dwbG-qUcNQGTHcPYWeTNdUCI(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)Lkotlin/Unit;
    .registers 3

    .line 1209
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->autoMatchKey:Ljava/lang/String;

    const-string v1, "\u672a\u627e\u5230\u6709\u6548\u5f39\u5e55"

    invoke-virtual {p0, v0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->showAutoMatchToastOnce(Ljava/lang/String;Ljava/lang/String;)V

    sget-object p0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    return-object p0
.end method

.method public static $r8$lambda$jzUg3vsU2rR7-PoKM-ecJLpmr9o(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Landroid/view/View;IIIIIIII)V
    .registers 10

    sub-int/2addr p5, p3

    sub-int/2addr p9, p7

    if-eq p5, p9, :cond_7

    .line 360
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->layoutExternalSubtitle()V

    :cond_7
    return-void
.end method

.method public static $r8$lambda$k1a7dS-noovVjRrQkwgEmL-Vp3U(Lkotlin/text/Regex;Ljava/lang/String;)Lkotlin/sequences/Sequence;
    .registers 5

    .line 0
    invoke-virtual {p1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    const/4 v0, 0x2

    const/4 v1, 0x0

    const/4 v2, 0x0

    .line 1489
    invoke-static {p0, p1, v2, v0, v1}, Lkotlin/text/Regex;->findAll$default(Lkotlin/text/Regex;Ljava/lang/CharSequence;IILjava/lang/Object;)Lkotlin/sequences/Sequence;

    move-result-object p0

    invoke-static {p0}, Lkotlin/sequences/SequencesKt___SequencesKt;->toList(Lkotlin/sequences/Sequence;)Ljava/util/List;

    move-result-object p0

    .line 1490
    invoke-interface {p0}, Ljava/util/List;->isEmpty()Z

    move-result v0

    if-eqz v0, :cond_19

    invoke-static {}, Lkotlin/sequences/SequencesKt__SequencesKt;->emptySequence()Lkotlin/sequences/Sequence;

    move-result-object p0

    return-object p0

    .line 1491
    :cond_19
    invoke-static {p0}, Lkotlin/collections/CollectionsKt___CollectionsKt;->last(Ljava/util/List;)Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Lkotlin/text/MatchResult;

    invoke-interface {v0}, Lkotlin/text/MatchResult;->getRange()Lkotlin/ranges/IntRange;

    move-result-object v0

    invoke-virtual {v0}, Lkotlin/ranges/IntProgression;->getLast()I

    move-result v0

    add-int/lit8 v0, v0, 0x1

    invoke-virtual {p1, v0}, Ljava/lang/String;->substring(I)Ljava/lang/String;

    move-result-object p1

    invoke-static {p1}, Lkotlin/text/StringsKt__StringsKt;->trim(Ljava/lang/CharSequence;)Ljava/lang/CharSequence;

    move-result-object p1

    invoke-virtual {p1}, Ljava/lang/Object;->toString()Ljava/lang/String;

    move-result-object p1

    .line 1492
    invoke-static {p1}, Lkotlin/text/StringsKt__StringsKt;->isBlank(Ljava/lang/CharSequence;)Z

    move-result v0

    if-eqz v0, :cond_40

    invoke-static {}, Lkotlin/sequences/SequencesKt__SequencesKt;->emptySequence()Lkotlin/sequences/Sequence;

    move-result-object p0

    return-object p0

    .line 1493
    :cond_40
    invoke-static {p0}, Lkotlin/collections/CollectionsKt___CollectionsKt;->asSequence(Ljava/lang/Iterable;)Lkotlin/sequences/Sequence;

    move-result-object p0

    new-instance v0, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$6b768c6b47bff528167a1e3f15751865;

    invoke-direct {v0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$6b768c6b47bff528167a1e3f15751865;-><init>(Ljava/lang/String;)V

    invoke-static {p0, v0}, Lkotlin/sequences/SequencesKt___SequencesKt;->mapNotNull(Lkotlin/sequences/Sequence;Lkotlin/jvm/functions/Function1;)Lkotlin/sequences/Sequence;

    move-result-object p0

    return-object p0
.end method

.method public static $r8$lambda$oNCyF_oWOIbrJfVAI1VFMlAq05U(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;I)Lkotlin/Unit;
    .registers 3

    const/4 v0, 0x1

    .line 1105
    invoke-virtual {p0, p1, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->showLoadedToast(IZ)V

    sget-object p0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    return-object p0
.end method

.method public static $r8$lambda$vLmwH6fg1rfHJY8y2-rIhIpq6rw(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Ltv/danmaku/ijk/media/player/IMediaPlayer;Ltv/danmaku/ijk/media/player/IjkTimedText;)V
    .registers 4

    if-eqz p2, :cond_13

    .line 1298
    invoke-virtual {p2}, Ltv/danmaku/ijk/media/player/IjkTimedText;->getText()Ljava/lang/String;

    move-result-object p1

    if-nez p1, :cond_9

    goto :goto_13

    .line 1299
    :cond_9
    iget-object p2, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleView:Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;

    new-instance v0, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$f6a0bbe77d824284f62ac18c52b6dc56;

    invoke-direct {v0, p1, p0}, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$f6a0bbe77d824284f62ac18c52b6dc56;-><init>(Ljava/lang/String;Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V

    invoke-virtual {p2, v0}, Landroid/view/View;->post(Ljava/lang/Runnable;)Z

    :cond_13
    :goto_13
    return-void
.end method

.method static constructor <clinit>()V
    .registers 0

    return-void
.end method

.method public constructor <init>(Landroid/content/Context;)V
    .registers 22

    move-object/from16 v0, p0

    move-object/from16 v1, p1

    const/high16 v2, 0x3f800000    # 1.0f

    .line 139
    invoke-static {v2}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v2

    const/4 v3, 0x0

    .line 141
    invoke-static {v3}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v4

    .line 0
    invoke-virtual {v1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    .line 79
    invoke-direct {v0}, Ljava/lang/Object;-><init>()V

    .line 86
    invoke-virtual {v1}, Landroid/content/Context;->getApplicationContext()Landroid/content/Context;

    move-result-object v5

    iput-object v5, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->appContext:Landroid/content/Context;

    .line 89
    new-instance v6, Landroid/widget/FrameLayout;

    invoke-direct {v6, v1}, Landroid/widget/FrameLayout;-><init>(Landroid/content/Context;)V

    iput-object v6, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->host:Landroid/widget/FrameLayout;

    .line 91
    new-instance v7, Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-direct {v7, v1}, Lcom/github/tvbox/osc/player/MyVideoView;-><init>(Landroid/content/Context;)V

    iput-object v7, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    .line 94
    invoke-static {}, Lcom/github/tvbox/osc/util/DanmuHelper;->useFrameEngine()Z

    move-result v8

    iput-boolean v8, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->frameDanmaku:Z

    if-eqz v8, :cond_37

    .line 96
    new-instance v8, Lcom/github/tvbox/osc/player/danmu/FrameDanmakuView;

    invoke-direct {v8, v1}, Lcom/github/tvbox/osc/player/danmu/FrameDanmakuView;-><init>(Landroid/content/Context;)V

    goto :goto_3c

    :cond_37
    new-instance v8, Lcom/github/tvbox/osc/mobile/ui/player/MobileDanmakuView;

    invoke-direct {v8, v1}, Lcom/github/tvbox/osc/mobile/ui/player/MobileDanmakuView;-><init>(Landroid/content/Context;)V

    :goto_3c
    iput-object v8, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmakuView:Landroid/view/View;

    .line 97
    new-instance v9, Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;

    invoke-direct {v9, v1}, Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;-><init>(Landroid/content/Context;)V

    iput-object v9, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleView:Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;

    .line 98
    new-instance v10, Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;

    invoke-direct {v10, v1}, Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;-><init>(Landroid/content/Context;)V

    iput-object v10, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->exoSubtitleView:Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;

    const/4 v11, -0x1

    .line 100
    iput v11, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleColorValue:I

    const/4 v12, 0x0

    const/4 v13, 0x1

    .line 107
    invoke-static {v12, v13, v12}, Lkotlinx/coroutines/SupervisorKt;->SupervisorJob$default(Lkotlinx/coroutines/Job;ILjava/lang/Object;)Lkotlinx/coroutines/CompletableJob;

    move-result-object v14

    invoke-static {}, Lkotlinx/coroutines/Dispatchers;->getIO()Lkotlinx/coroutines/CoroutineDispatcher;

    move-result-object v15

    invoke-interface {v14, v15}, Lkotlin/coroutines/CoroutineContext;->plus(Lkotlin/coroutines/CoroutineContext;)Lkotlin/coroutines/CoroutineContext;

    move-result-object v14

    invoke-static {v14}, Lkotlinx/coroutines/CoroutineScopeKt;->CoroutineScope(Lkotlin/coroutines/CoroutineContext;)Lkotlinx/coroutines/CoroutineScope;

    move-result-object v14

    iput-object v14, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->ioScope:Lkotlinx/coroutines/CoroutineScope;

    .line 112
    new-instance v14, Landroid/os/Handler;

    invoke-static {}, Landroid/os/Looper;->getMainLooper()Landroid/os/Looper;

    move-result-object v15

    invoke-direct {v14, v15}, Landroid/os/Handler;-><init>(Landroid/os/Looper;)V

    iput-object v14, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->main:Landroid/os/Handler;

    .line 113
    new-instance v14, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackWatchTimer;

    invoke-direct {v14}, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackWatchTimer;-><init>()V

    iput-object v14, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->watchTimer:Lcom/github/tvbox/osc/mobile/ui/player/PlaybackWatchTimer;

    .line 115
    new-instance v14, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$ticker$1;

    invoke-direct {v14, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$ticker$1;-><init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V

    iput-object v14, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->ticker:Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$ticker$1;

    .line 127
    const-string v14, ""

    const/4 v15, 0x2

    invoke-static {v14, v12, v15, v12}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v13

    iput-object v13, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->title$delegate:Landroidx/compose/runtime/MutableState;

    .line 129
    sget-object v13, Ljava/lang/Boolean;->FALSE:Ljava/lang/Boolean;

    invoke-static {v13, v12, v15, v12}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v11

    iput-object v11, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->playing$delegate:Landroidx/compose/runtime/MutableState;

    const-wide/16 v16, 0x0

    .line 131
    invoke-static/range {v16 .. v17}, Landroidx/compose/runtime/SnapshotLongStateKt;->mutableLongStateOf(J)Landroidx/compose/runtime/MutableLongState;

    move-result-object v11

    iput-object v11, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->position$delegate:Landroidx/compose/runtime/MutableLongState;

    .line 133
    invoke-static/range {v16 .. v17}, Landroidx/compose/runtime/SnapshotLongStateKt;->mutableLongStateOf(J)Landroidx/compose/runtime/MutableLongState;

    move-result-object v11

    iput-object v11, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->duration$delegate:Landroidx/compose/runtime/MutableLongState;

    .line 135
    invoke-static {v3}, Landroidx/compose/runtime/SnapshotIntStateKt;->mutableIntStateOf(I)Landroidx/compose/runtime/MutableIntState;

    move-result-object v11

    iput-object v11, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->buffered$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 137
    invoke-static {v3}, Landroidx/compose/runtime/SnapshotIntStateKt;->mutableIntStateOf(I)Landroidx/compose/runtime/MutableIntState;

    move-result-object v11

    iput-object v11, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->playState$delegate:Landroidx/compose/runtime/MutableIntState;

    invoke-static {v3}, Landroidx/compose/runtime/SnapshotIntStateKt;->mutableIntStateOf(I)Landroidx/compose/runtime/MutableIntState;

    move-result-object v11

    iput-object v11, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->mpvTracksRevision$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 139
    sget-object v11, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->INSTANCE:Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;

    invoke-virtual {v11}, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->getRememberSpeed()Z

    move-result v18

    if-eqz v18, :cond_b7

    const-string v3, "play_speed"

    invoke-static {v3, v2}, Lcom/orhanobut/hawk/Hawk;->get(Ljava/lang/String;Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v2

    check-cast v2, Ljava/lang/Float;

    :cond_b7
    invoke-virtual {v2}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    invoke-virtual {v2}, Ljava/lang/Number;->floatValue()F

    move-result v2

    invoke-static {v2}, Landroidx/compose/runtime/PrimitiveSnapshotStateKt;->mutableFloatStateOf(F)Landroidx/compose/runtime/MutableFloatState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->speed$delegate:Landroidx/compose/runtime/MutableFloatState;

    .line 141
    const-string v2, "play_scale"

    invoke-static {v2, v4}, Lcom/orhanobut/hawk/Hawk;->get(Ljava/lang/String;Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v2

    invoke-virtual {v2}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    check-cast v2, Ljava/lang/Number;

    invoke-virtual {v2}, Ljava/lang/Number;->intValue()I

    move-result v2

    invoke-static {v2}, Landroidx/compose/runtime/SnapshotIntStateKt;->mutableIntStateOf(I)Landroidx/compose/runtime/MutableIntState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->scale$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 143
    const-string v2, "play_type"

    invoke-static {v15}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v3

    invoke-static {v2, v3}, Lcom/orhanobut/hawk/Hawk;->get(Ljava/lang/String;Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v2

    invoke-virtual {v2}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    check-cast v2, Ljava/lang/Number;

    invoke-virtual {v2}, Ljava/lang/Number;->intValue()I

    move-result v2

    invoke-static {v2}, Landroidx/compose/runtime/SnapshotIntStateKt;->mutableIntStateOf(I)Landroidx/compose/runtime/MutableIntState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->engine$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 146
    invoke-static {v14, v12, v15, v12}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->parseFrom$delegate:Landroidx/compose/runtime/MutableState;

    .line 149
    invoke-static {v13, v12, v15, v12}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->canReparse$delegate:Landroidx/compose/runtime/MutableState;

    .line 152
    invoke-static {v13, v12, v15, v12}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->reparseBusy$delegate:Landroidx/compose/runtime/MutableState;

    .line 154
    invoke-static {v14, v12, v15, v12}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->message$delegate:Landroidx/compose/runtime/MutableState;

    .line 158
    new-instance v2, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$c03be6182763a9383c5af12f34bec7af;

    invoke-direct {v2, v0}, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$c03be6182763a9383c5af12f34bec7af;-><init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->errorWatchdog:Ljava/lang/Runnable;

    .line 170
    invoke-static {v13, v12, v15, v12}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->hasDanmaku$delegate:Landroidx/compose/runtime/MutableState;

    .line 172
    invoke-static {}, Lcom/github/tvbox/osc/util/DanmuHelper;->isOpen()Z

    move-result v2

    invoke-static {v2}, Ljava/lang/Boolean;->valueOf(Z)Ljava/lang/Boolean;

    move-result-object v2

    invoke-static {v2, v12, v15, v12}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmakuOn$delegate:Landroidx/compose/runtime/MutableState;

    .line 174
    invoke-static {v13, v12, v15, v12}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleOn$delegate:Landroidx/compose/runtime/MutableState;

    .line 176
    invoke-static/range {v16 .. v17}, Landroidx/compose/runtime/SnapshotLongStateKt;->mutableLongStateOf(J)Landroidx/compose/runtime/MutableLongState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleDelay$delegate:Landroidx/compose/runtime/MutableLongState;

    .line 178
    invoke-virtual {v11}, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->getVideoDecode()I

    move-result v2

    invoke-static {v2}, Landroidx/compose/runtime/SnapshotIntStateKt;->mutableIntStateOf(I)Landroidx/compose/runtime/MutableIntState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoDecode$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 180
    invoke-virtual {v11}, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->getAudioDecode()I

    move-result v2

    invoke-static {v2}, Landroidx/compose/runtime/SnapshotIntStateKt;->mutableIntStateOf(I)Landroidx/compose/runtime/MutableIntState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->audioDecode$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 182
    invoke-virtual {v11}, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->getDolbyVisionOutput()I

    move-result v2

    invoke-static {v2}, Landroidx/compose/runtime/SnapshotIntStateKt;->mutableIntStateOf(I)Landroidx/compose/runtime/MutableIntState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->dolbyVisionOutput$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 184
    invoke-static {}, Lkotlin/collections/CollectionsKt__CollectionsKt;->emptyList()Ljava/util/List;

    move-result-object v2

    invoke-static {v2, v12, v15, v12}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->discChapters$delegate:Landroidx/compose/runtime/MutableState;

    .line 186
    invoke-static {}, Lkotlin/collections/CollectionsKt__CollectionsKt;->emptyList()Ljava/util/List;

    move-result-object v2

    invoke-static {v2, v12, v15, v12}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->discEditions$delegate:Landroidx/compose/runtime/MutableState;

    .line 188
    const-string v2, "mobile_sub_pos"

    invoke-static {v2, v4}, Lcom/orhanobut/hawk/Hawk;->get(Ljava/lang/String;Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v2

    invoke-virtual {v2}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    check-cast v2, Ljava/lang/Number;

    invoke-virtual {v2}, Ljava/lang/Number;->intValue()I

    move-result v2

    invoke-static {v2}, Landroidx/compose/runtime/SnapshotIntStateKt;->mutableIntStateOf(I)Landroidx/compose/runtime/MutableIntState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitlePosition$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 191
    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSubtitlePosition()I

    move-result v2

    invoke-static {v2}, Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleViewKt;->subtitleLift(I)F

    move-result v2

    const/high16 v3, 0x42c80000    # 100.0f

    mul-float/2addr v2, v3

    float-to-int v2, v2

    invoke-static {v2}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v2

    const-string v3, "mobile_sub_offset_percent"

    invoke-static {v3, v2}, Lcom/orhanobut/hawk/Hawk;->get(Ljava/lang/String;Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v2

    invoke-virtual {v2}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    check-cast v2, Ljava/lang/Number;

    invoke-virtual {v2}, Ljava/lang/Number;->intValue()I

    move-result v2

    const/16 v3, 0x3c

    const/4 v12, 0x0

    invoke-static {v2, v12, v3}, Lkotlin/ranges/RangesKt___RangesKt;->coerceIn(III)I

    move-result v2

    .line 190
    invoke-static {v2}, Landroidx/compose/runtime/SnapshotIntStateKt;->mutableIntStateOf(I)Landroidx/compose/runtime/MutableIntState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleOffsetPercent$delegate:Landroidx/compose/runtime/MutableIntState;

    const/16 v2, 0x18

    .line 194
    invoke-static {v2}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v2

    const-string v3, "mobile_sub_text_size"

    invoke-static {v3, v2}, Lcom/orhanobut/hawk/Hawk;->get(Ljava/lang/String;Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v2

    invoke-virtual {v2}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    check-cast v2, Ljava/lang/Number;

    invoke-virtual {v2}, Ljava/lang/Number;->intValue()I

    move-result v2

    const/16 v3, 0xc

    const/16 v12, 0x48

    invoke-static {v2, v3, v12}, Lkotlin/ranges/RangesKt___RangesKt;->coerceIn(III)I

    move-result v2

    invoke-static {v2}, Landroidx/compose/runtime/SnapshotIntStateKt;->mutableIntStateOf(I)Landroidx/compose/runtime/MutableIntState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleSize$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 196
    const-string v2, "mobile_sub_color"

    invoke-static {v2, v4}, Lcom/orhanobut/hawk/Hawk;->get(Ljava/lang/String;Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v2

    invoke-virtual {v2}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    check-cast v2, Ljava/lang/Number;

    invoke-virtual {v2}, Ljava/lang/Number;->intValue()I

    move-result v2

    invoke-static {v2}, Landroidx/compose/runtime/SnapshotIntStateKt;->mutableIntStateOf(I)Landroidx/compose/runtime/MutableIntState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleColor$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 198
    const-string v2, "mobile_sub_stroke"

    invoke-static {v2, v13}, Lcom/orhanobut/hawk/Hawk;->get(Ljava/lang/String;Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v2

    move/from16 v19, v3

    const/4 v3, 0x0

    invoke-static {v2, v3, v15, v3}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleStroke$delegate:Landroidx/compose/runtime/MutableState;

    .line 200
    invoke-static {}, Lcom/github/tvbox/osc/util/DanmuHelper;->getMaxLine()I

    move-result v2

    invoke-static {v2}, Landroidx/compose/runtime/SnapshotIntStateKt;->mutableIntStateOf(I)Landroidx/compose/runtime/MutableIntState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmakuLines$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 202
    invoke-static {}, Lcom/github/tvbox/osc/util/DanmuHelper;->getSizeScale()F

    move-result v2

    invoke-static {v2}, Landroidx/compose/runtime/PrimitiveSnapshotStateKt;->mutableFloatStateOf(F)Landroidx/compose/runtime/MutableFloatState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmakuScale$delegate:Landroidx/compose/runtime/MutableFloatState;

    .line 204
    invoke-static {}, Lcom/github/tvbox/osc/util/DanmuHelper;->getSpeed()F

    move-result v2

    invoke-static {v2}, Landroidx/compose/runtime/PrimitiveSnapshotStateKt;->mutableFloatStateOf(F)Landroidx/compose/runtime/MutableFloatState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmakuSpeed$delegate:Landroidx/compose/runtime/MutableFloatState;

    .line 206
    invoke-static {}, Lcom/github/tvbox/osc/util/DanmuHelper;->getAlpha()F

    move-result v2

    invoke-static {v2}, Landroidx/compose/runtime/PrimitiveSnapshotStateKt;->mutableFloatStateOf(F)Landroidx/compose/runtime/MutableFloatState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmakuAlpha$delegate:Landroidx/compose/runtime/MutableFloatState;

    .line 208
    invoke-static {}, Lcom/github/tvbox/osc/util/DanmuHelper;->getStroke()I

    move-result v2

    invoke-static {v2}, Landroidx/compose/runtime/SnapshotIntStateKt;->mutableIntStateOf(I)Landroidx/compose/runtime/MutableIntState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmakuStroke$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 210
    invoke-static {}, Lcom/github/tvbox/osc/util/DanmuHelper;->getMargin()I

    move-result v2

    invoke-static {v2}, Landroidx/compose/runtime/SnapshotIntStateKt;->mutableIntStateOf(I)Landroidx/compose/runtime/MutableIntState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmakuMargin$delegate:Landroidx/compose/runtime/MutableIntState;

    const/4 v3, 0x0

    .line 212
    invoke-static {v13, v3, v15, v3}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->muted$delegate:Landroidx/compose/runtime/MutableState;

    const/4 v2, 0x0

    .line 214
    invoke-static {v2}, Landroidx/compose/runtime/PrimitiveSnapshotStateKt;->mutableFloatStateOf(F)Landroidx/compose/runtime/MutableFloatState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoAspect$delegate:Landroidx/compose/runtime/MutableFloatState;

    .line 216
    invoke-static {v14, v3, v15, v3}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoSizeText$delegate:Landroidx/compose/runtime/MutableState;

    .line 219
    invoke-static/range {v16 .. v17}, Landroidx/compose/runtime/SnapshotLongStateKt;->mutableLongStateOf(J)Landroidx/compose/runtime/MutableLongState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->tcpSpeed$delegate:Landroidx/compose/runtime/MutableLongState;

    .line 221
    invoke-static {v13, v3, v15, v3}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->mirrored$delegate:Landroidx/compose/runtime/MutableState;

    .line 223
    invoke-static {v13, v3, v15, v3}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->flipY$delegate:Landroidx/compose/runtime/MutableState;

    .line 226
    invoke-static {v13, v3, v15, v3}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->audioOnly$delegate:Landroidx/compose/runtime/MutableState;

    .line 229
    invoke-static {v14, v3, v15, v3}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->mediaPoster$delegate:Landroidx/compose/runtime/MutableState;

    .line 231
    invoke-static {v14, v3, v15, v3}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->singer$delegate:Landroidx/compose/runtime/MutableState;

    .line 233
    invoke-static {v14, v3, v15, v3}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->currentLyric$delegate:Landroidx/compose/runtime/MutableState;

    .line 235
    invoke-static {v14, v3, v15, v3}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->nextLyric$delegate:Landroidx/compose/runtime/MutableState;

    .line 237
    const-string v2, "mobile_bg_play"

    invoke-static {v2, v13}, Lcom/orhanobut/hawk/Hawk;->get(Ljava/lang/String;Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v2

    invoke-static {v2, v3, v15, v3}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->backgroundPlayback$delegate:Landroidx/compose/runtime/MutableState;

    const/16 v18, 0x0

    .line 239
    invoke-static/range {v18 .. v18}, Landroidx/compose/runtime/SnapshotIntStateKt;->mutableIntStateOf(I)Landroidx/compose/runtime/MutableIntState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->sleepMinutes$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 241
    invoke-static/range {v18 .. v18}, Landroidx/compose/runtime/SnapshotIntStateKt;->mutableIntStateOf(I)Landroidx/compose/runtime/MutableIntState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->skipIntro$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 243
    invoke-static/range {v18 .. v18}, Landroidx/compose/runtime/SnapshotIntStateKt;->mutableIntStateOf(I)Landroidx/compose/runtime/MutableIntState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->skipOutro$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 245
    sget-object v2, Lcom/github/tvbox/osc/mobile/ui/player/RepeatMode;->Order:Lcom/github/tvbox/osc/mobile/ui/player/RepeatMode;

    invoke-static {v2, v3, v15, v3}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->repeat$delegate:Landroidx/compose/runtime/MutableState;

    .line 247
    invoke-virtual {v11}, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->getLongPressSpeed()F

    move-result v2

    invoke-static {v2}, Landroidx/compose/runtime/PrimitiveSnapshotStateKt;->mutableFloatStateOf(F)Landroidx/compose/runtime/MutableFloatState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->longPressSpeed$delegate:Landroidx/compose/runtime/MutableFloatState;

    .line 249
    invoke-static {v13, v3, v15, v3}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->boostActive$delegate:Landroidx/compose/runtime/MutableState;

    .line 251
    sget-object v2, Ljava/lang/Boolean;->TRUE:Ljava/lang/Boolean;

    const-string v13, "mobile_osd_time"

    invoke-static {v13, v2}, Lcom/orhanobut/hawk/Hawk;->get(Ljava/lang/String;Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v13

    invoke-static {v13, v3, v15, v3}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v13

    iput-object v13, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->osdTime$delegate:Landroidx/compose/runtime/MutableState;

    .line 253
    const-string v13, "mobile_osd_speed"

    invoke-static {v13, v2}, Lcom/orhanobut/hawk/Hawk;->get(Ljava/lang/String;Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v13

    invoke-static {v13, v3, v15, v3}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v13

    iput-object v13, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->osdSpeed$delegate:Landroidx/compose/runtime/MutableState;

    .line 255
    const-string v13, "mobile_osd_progress"

    invoke-static {v13, v2}, Lcom/orhanobut/hawk/Hawk;->get(Ljava/lang/String;Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v13

    invoke-static {v13, v3, v15, v3}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v13

    iput-object v13, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->osdProgress$delegate:Landroidx/compose/runtime/MutableState;

    .line 257
    const-string v13, "mobile_osd_title"

    invoke-static {v13, v2}, Lcom/orhanobut/hawk/Hawk;->get(Ljava/lang/String;Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v2

    invoke-static {v2, v3, v15, v3}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->osdTitle$delegate:Landroidx/compose/runtime/MutableState;

    .line 259
    const-string v2, "mobile_osd_font"

    invoke-static/range {v19 .. v19}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v3

    invoke-static {v2, v3}, Lcom/orhanobut/hawk/Hawk;->get(Ljava/lang/String;Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v2

    invoke-virtual {v2}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    check-cast v2, Ljava/lang/Number;

    invoke-virtual {v2}, Ljava/lang/Number;->intValue()I

    move-result v2

    invoke-static {v2}, Landroidx/compose/runtime/SnapshotIntStateKt;->mutableIntStateOf(I)Landroidx/compose/runtime/MutableIntState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->osdFontSize$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 262
    const-string v2, "mobile_btm_progress"

    invoke-static {v2, v4}, Lcom/orhanobut/hawk/Hawk;->get(Ljava/lang/String;Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v2

    invoke-virtual {v2}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    check-cast v2, Ljava/lang/Number;

    invoke-virtual {v2}, Ljava/lang/Number;->intValue()I

    move-result v2

    invoke-static {v2}, Landroidx/compose/runtime/SnapshotIntStateKt;->mutableIntStateOf(I)Landroidx/compose/runtime/MutableIntState;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->bottomProgress$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 264
    new-instance v2, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$10c4317fae73804da5062c776457255f;

    invoke-direct {v2}, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$10c4317fae73804da5062c776457255f;-><init>()V

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->sleepTask:Ljava/lang/Runnable;

    .line 294
    invoke-static {}, Lkotlin/collections/CollectionsKt__CollectionsKt;->emptyList()Ljava/util/List;

    move-result-object v2

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->lyricLines:Ljava/util/List;

    .line 298
    iput-object v14, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->mediaHistoryApi:Ljava/lang/String;

    .line 303
    new-instance v2, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$progress$1;

    invoke-direct {v2, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$progress$1;-><init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V

    iput-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->progress:Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$progress$1;

    .line 324
    new-instance v3, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$noisyReceiver$1;

    invoke-direct {v3, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$noisyReceiver$1;-><init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V

    iput-object v3, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->noisyReceiver:Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$noisyReceiver$1;

    .line 334
    invoke-virtual {v11}, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->getRender()I

    move-result v4

    iput v4, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->activeRender:I

    .line 340
    sget-object v4, Lcom/github/tvbox/osc/mobile/data/WatchTimeStore;->INSTANCE:Lcom/github/tvbox/osc/mobile/data/WatchTimeStore;

    invoke-virtual {v5}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    invoke-virtual {v4, v5}, Lcom/github/tvbox/osc/mobile/data/WatchTimeStore;->initialize(Landroid/content/Context;)V

    .line 341
    invoke-static {}, Lorg/greenrobot/eventbus/EventBus;->getDefault()Lorg/greenrobot/eventbus/EventBus;

    move-result-object v4

    invoke-virtual {v4, v0}, Lorg/greenrobot/eventbus/EventBus;->register(Ljava/lang/Object;)V

    const/high16 v4, -0x1000000

    .line 342
    invoke-virtual {v6, v4}, Landroid/view/View;->setBackgroundColor(I)V

    .line 343
    new-instance v4, Landroid/widget/FrameLayout$LayoutParams;

    const/4 v11, -0x1

    invoke-direct {v4, v11, v11}, Landroid/widget/FrameLayout$LayoutParams;-><init>(II)V

    invoke-virtual {v6, v7, v4}, Landroid/view/ViewGroup;->addView(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V

    const/4 v4, 0x0

    .line 344
    invoke-virtual {v8, v4}, Landroid/view/View;->setClickable(Z)V

    .line 345
    invoke-virtual {v8, v4}, Landroid/view/View;->setFocusable(Z)V

    .line 346
    new-instance v13, Landroid/widget/FrameLayout$LayoutParams;

    invoke-direct {v13, v11, v11}, Landroid/widget/FrameLayout$LayoutParams;-><init>(II)V

    invoke-virtual {v6, v8, v13}, Landroid/view/ViewGroup;->addView(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V

    const/16 v11, 0x51

    .line 347
    invoke-virtual {v9, v11}, Landroid/widget/TextView;->setGravity(I)V

    const/16 v13, 0x30

    .line 348
    invoke-virtual {v9, v13, v4, v13, v12}, Landroid/view/View;->setPadding(IIII)V

    .line 349
    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSubtitleSize()I

    move-result v12

    int-to-float v12, v12

    invoke-virtual {v9, v12}, Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;->setTextSize(F)V

    const/16 v12, 0x8

    .line 350
    invoke-virtual {v9, v12}, Landroid/view/View;->setVisibility(I)V

    .line 351
    invoke-virtual {v9, v4}, Landroid/view/View;->setClickable(Z)V

    .line 354
    new-instance v4, Landroid/widget/FrameLayout$LayoutParams;

    const/4 v13, -0x2

    move/from16 v19, v15

    const/4 v15, -0x1

    invoke-direct {v4, v15, v13, v11}, Landroid/widget/FrameLayout$LayoutParams;-><init>(III)V

    .line 352
    invoke-virtual {v6, v9, v4}, Landroid/view/ViewGroup;->addView(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V

    .line 356
    invoke-virtual {v10, v12}, Landroid/view/View;->setVisibility(I)V

    .line 357
    new-instance v4, Landroid/widget/FrameLayout$LayoutParams;

    invoke-direct {v4, v15, v15}, Landroid/widget/FrameLayout$LayoutParams;-><init>(II)V

    invoke-virtual {v6, v10, v4}, Landroid/view/ViewGroup;->addView(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V

    .line 359
    new-instance v4, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$fd946c55ce0dbbf1f1b04c62da7a91ef;

    invoke-direct {v4, v0}, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$fd946c55ce0dbbf1f1b04c62da7a91ef;-><init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V

    invoke-virtual {v6, v4}, Landroid/view/View;->addOnLayoutChangeListener(Landroid/view/View$OnLayoutChangeListener;)V

    .line 362
    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSubtitleSize()I

    move-result v4

    invoke-virtual {v10, v4}, Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;->setSubtitleSize(I)V

    .line 363
    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSubtitleOffsetPercent()I

    move-result v4

    const/4 v12, 0x0

    invoke-virtual {v0, v4, v12}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->applySubtitleOffset(IZ)V

    .line 364
    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSubtitleColor()I

    move-result v4

    invoke-virtual {v0, v4}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->applySubtitleColor(I)V

    .line 365
    iget v4, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleColorValue:I

    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSubtitleStroke()Ljava/lang/Boolean;

    move-result-object v6

    invoke-virtual {v6}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    invoke-virtual {v6}, Ljava/lang/Boolean;->booleanValue()Z

    move-result v6

    invoke-virtual {v10, v4, v6}, Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;->setSubtitleStyle(IZ)V

    .line 366
    new-instance v4, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$2fa48b125aa3ffe173aba29810827606;

    invoke-direct {v4, v0}, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$2fa48b125aa3ffe173aba29810827606;-><init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V

    .line 367
    instance-of v6, v8, Lcom/github/tvbox/osc/player/danmu/FrameDanmakuView;

    if-eqz v6, :cond_3d5

    .line 368
    move-object v6, v8

    check-cast v6, Lcom/github/tvbox/osc/player/danmu/FrameDanmakuView;

    .line 369
    invoke-virtual {v1}, Landroid/content/Context;->getApplicationInfo()Landroid/content/pm/ApplicationInfo;

    move-result-object v1

    iget v1, v1, Landroid/content/pm/ApplicationInfo;->flags:I

    and-int/lit8 v1, v1, 0x2

    if-eqz v1, :cond_3c9

    const/4 v13, 0x1

    goto :goto_3ca

    :cond_3c9
    const/4 v13, 0x0

    .line 368
    :goto_3ca
    invoke-virtual {v6, v13}, Lcom/github/tvbox/osc/player/danmu/FrameDanmakuView;->setStatsEnabled(Z)V

    .line 371
    new-instance v1, Lcom/github/tvbox/osc/player/danmu/FrameDanmuController;

    check-cast v8, Lcom/github/tvbox/osc/player/danmu/FrameDanmakuView;

    invoke-direct {v1, v7, v4, v8}, Lcom/github/tvbox/osc/player/danmu/FrameDanmuController;-><init>(Lcom/github/tvbox/osc/player/MyVideoView;Lcom/github/tvbox/osc/player/danmu/DanmuStateListener;Lcom/github/tvbox/osc/player/danmu/FrameDanmakuView;)V

    goto :goto_3dc

    .line 373
    :cond_3d5
    new-instance v1, Lcom/github/tvbox/osc/player/danmu/DanmuLoadController;

    check-cast v8, Lcom/github/tvbox/osc/mobile/ui/player/MobileDanmakuView;

    invoke-direct {v1, v7, v4, v8}, Lcom/github/tvbox/osc/player/danmu/DanmuLoadController;-><init>(Lcom/github/tvbox/osc/player/MyVideoView;Lcom/github/tvbox/osc/player/danmu/DanmuStateListener;Lmaster/flame/danmaku/ui/widget/DanmakuView;)V

    .line 367
    :goto_3dc
    iput-object v1, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmuController:Lcom/github/tvbox/osc/player/danmu/DanmuController;

    .line 375
    invoke-virtual {v7, v2}, Lxyz/doikki/videoplayer/player/VideoView;->setProgressManager(Lxyz/doikki/videoplayer/player/ProgressManager;)V

    .line 376
    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getScale()I

    move-result v1

    invoke-virtual {v7, v1}, Lxyz/doikki/videoplayer/player/VideoView;->setScreenScaleType(I)V

    .line 377
    new-instance v1, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$2;

    invoke-direct {v1, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$2;-><init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V

    invoke-virtual {v7, v1}, Lxyz/doikki/videoplayer/player/VideoView;->addOnStateChangeListener(Lxyz/doikki/videoplayer/player/VideoView$OnStateChangeListener;)V

    .line 439
    new-instance v1, Landroid/content/IntentFilter;

    const-string v2, "android.media.AUDIO_BECOMING_NOISY"

    invoke-direct {v1, v2}, Landroid/content/IntentFilter;-><init>(Ljava/lang/String;)V

    const/4 v2, 0x4

    .line 436
    invoke-static {v5, v3, v1, v2}, Landroidx/core/content/ContextCompat;->registerReceiver(Landroid/content/Context;Landroid/content/BroadcastReceiver;Landroid/content/IntentFilter;I)Landroid/content/Intent;

    const/16 v18, 0x0

    .line 452
    invoke-static/range {v18 .. v18}, Landroidx/compose/runtime/SnapshotIntStateKt;->mutableIntStateOf(I)Landroidx/compose/runtime/MutableIntState;

    move-result-object v1

    iput-object v1, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->playToken$delegate:Landroidx/compose/runtime/MutableIntState;

    move/from16 v1, v19

    const/4 v3, 0x0

    .line 1004
    invoke-static {v14, v3, v1, v3}, Landroidx/compose/runtime/SnapshotStateKt;->mutableStateOf$default(Ljava/lang/Object;Landroidx/compose/runtime/SnapshotMutationPolicy;ILjava/lang/Object;)Landroidx/compose/runtime/MutableState;

    move-result-object v1

    iput-object v1, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->episodeTitle$delegate:Landroidx/compose/runtime/MutableState;

    .line 1111
    const-string v1, "mobile_danmaku_offset"

    invoke-static/range {v16 .. v17}, Ljava/lang/Long;->valueOf(J)Ljava/lang/Long;

    move-result-object v2

    invoke-static {v1, v2}, Lcom/orhanobut/hawk/Hawk;->get(Ljava/lang/String;Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v1

    invoke-virtual {v1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    check-cast v1, Ljava/lang/Number;

    invoke-virtual {v1}, Ljava/lang/Number;->longValue()J

    move-result-wide v1

    invoke-static {v1, v2}, Landroidx/compose/runtime/SnapshotLongStateKt;->mutableLongStateOf(J)Landroidx/compose/runtime/MutableLongState;

    move-result-object v1

    iput-object v1, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmakuOffsetMs$delegate:Landroidx/compose/runtime/MutableLongState;

    return-void
.end method

.method public static final synthetic access$applyPlaybackSpeed(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V
    .registers 1

    .line 79
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->applyPlaybackSpeed()V

    return-void
.end method

.method public static final synthetic access$autoMatchShellDanmaku(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Lcom/github/tvbox/osc/mobile/data/PlayRequest;Ljava/lang/String;)V
    .registers 3

    .line 79
    invoke-virtual {p0, p1, p2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->autoMatchShellDanmaku(Lcom/github/tvbox/osc/mobile/data/PlayRequest;Ljava/lang/String;)V

    return-void
.end method

.method public static final synthetic access$bindSubtitle(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V
    .registers 1

    .line 79
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->bindSubtitle()V

    return-void
.end method

.method public static final synthetic access$finishPrime(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V
    .registers 1

    .line 79
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->finishPrime()V

    return-void
.end method

.method public static final synthetic access$getDanmuController$p(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)Lcom/github/tvbox/osc/player/danmu/DanmuController;
    .registers 1

    .line 79
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmuController:Lcom/github/tvbox/osc/player/danmu/DanmuController;

    return-object p0
.end method

.method public static final synthetic access$getErrorWatchdog$p(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)Ljava/lang/Runnable;
    .registers 1

    .line 79
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->errorWatchdog:Ljava/lang/Runnable;

    return-object p0
.end method

.method public static final synthetic access$getLiveRecoveryAttempted$p(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)Z
    .registers 1

    .line 79
    iget-boolean p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->liveRecoveryAttempted:Z

    return p0
.end method

.method public static final synthetic access$getMain$p(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)Landroid/os/Handler;
    .registers 1

    .line 79
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->main:Landroid/os/Handler;

    return-object p0
.end method

.method public static final synthetic access$getMediaHistoryApi$p(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)Ljava/lang/String;
    .registers 1

    .line 79
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->mediaHistoryApi:Ljava/lang/String;

    return-object p0
.end method

.method public static final synthetic access$getPauseOnPrepared$p(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)Z
    .registers 1

    .line 79
    iget-boolean p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->pauseOnPrepared:Z

    return p0
.end method

.method public static final synthetic access$getRequest$p(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)Lcom/github/tvbox/osc/mobile/data/PlayRequest;
    .registers 1

    .line 79
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    return-object p0
.end method

.method public static final synthetic access$getResumePosition$p(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)J
    .registers 3

    .line 79
    iget-wide v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->resumePosition:J

    return-wide v0
.end method

.method public static final synthetic access$getTicker$p(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$ticker$1;
    .registers 1

    .line 79
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->ticker:Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$ticker$1;

    return-object p0
.end method

.method public static final synthetic access$refreshLivePlayback(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)Z
    .registers 1

    .line 79
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->refreshLivePlayback()Z

    move-result p0

    return p0
.end method

.method public static final synthetic access$seekPlayerTo(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;J)V
    .registers 3

    .line 79
    invoke-virtual {p0, p1, p2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->seekPlayerTo(J)V

    return-void
.end method

.method public static final synthetic access$setDuration(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;J)V
    .registers 3

    .line 79
    invoke-virtual {p0, p1, p2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setDuration(J)V

    return-void
.end method

.method public static final synthetic access$setLiveRecoveryAttempted$p(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Z)V
    .registers 2

    .line 79
    iput-boolean p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->liveRecoveryAttempted:Z

    return-void
.end method

.method public static final synthetic access$setMessage(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Ljava/lang/String;)V
    .registers 2

    .line 79
    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setMessage(Ljava/lang/String;)V

    return-void
.end method

.method public static final synthetic access$setPlayState(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;I)V
    .registers 2

    .line 79
    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setPlayState(I)V

    return-void
.end method

.method public static final synthetic access$setPlaying(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Z)V
    .registers 2

    .line 79
    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setPlaying(Z)V

    return-void
.end method

.method public static final synthetic access$setReparseBusy(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Z)V
    .registers 2

    .line 79
    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setReparseBusy(Z)V

    return-void
.end method

.method public static final synthetic access$setResumePosition$p(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;J)V
    .registers 3

    .line 79
    iput-wide p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->resumePosition:J

    return-void
.end method

.method public static final synthetic access$shouldCountWatchTime(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;I)Z
    .registers 2

    .line 79
    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->shouldCountWatchTime(I)Z

    move-result p0

    return p0
.end method

.method public static final synthetic access$showAutoMatchToastOnce(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Ljava/lang/String;Ljava/lang/String;)V
    .registers 3

    .line 79
    invoke-virtual {p0, p1, p2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->showAutoMatchToastOnce(Ljava/lang/String;Ljava/lang/String;)V

    return-void
.end method

.method public static final synthetic access$syncProgress(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V
    .registers 1

    .line 79
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->syncProgress()V

    return-void
.end method

.method public static final synthetic access$syncVideoSize(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V
    .registers 1

    .line 79
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->syncVideoSize()V

    return-void
.end method

.method public static final synthetic access$toast(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Ljava/lang/String;)V
    .registers 2

    .line 79
    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->toast(Ljava/lang/String;)V

    return-void
.end method

.method public static synthetic applySubtitleOffset$default(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;IZILjava/lang/Object;)V
    .registers 5

    and-int/lit8 p3, p3, 0x2

    if-eqz p3, :cond_5

    const/4 p2, 0x1

    .line 843
    :cond_5
    invoke-virtual {p0, p1, p2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->applySubtitleOffset(IZ)V

    return-void
.end method

.method public static synthetic autoMatchDanmaku$default(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Lcom/github/tvbox/osc/mobile/data/PlayRequest;ZILjava/lang/Object;)V
    .registers 5

    and-int/lit8 p3, p3, 0x2

    if-eqz p3, :cond_5

    const/4 p2, 0x0

    .line 1155
    :cond_5
    invoke-virtual {p0, p1, p2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->autoMatchDanmaku(Lcom/github/tvbox/osc/mobile/data/PlayRequest;Z)V

    return-void
.end method

.method public static final bindSubtitle$lambda$0$0(Ljava/lang/String;Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V
    .registers 3

    .line 1300
    new-instance v0, Lcom/github/tvbox/osc/subtitle/model/Subtitle;

    invoke-direct {v0}, Lcom/github/tvbox/osc/subtitle/model/Subtitle;-><init>()V

    .line 1301
    iput-object p0, v0, Lcom/github/tvbox/osc/subtitle/model/Subtitle;->content:Ljava/lang/String;

    .line 1302
    iget-object p0, p1, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleView:Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;

    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;->onSubtitleChanged(Lcom/github/tvbox/osc/subtitle/model/Subtitle;)V

    return-void
.end method

.method public static final bindSubtitle$lambda$1$0(ILcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Ljava/util/List;)V
    .registers 4

    .line 1310
    iget v0, p1, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleGeneration:I

    if-ne p0, v0, :cond_f

    iget-object p0, p1, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->exoSubtitleView:Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;

    if-nez p2, :cond_c

    invoke-static {}, Lkotlin/collections/CollectionsKt__CollectionsKt;->emptyList()Ljava/util/List;

    move-result-object p2

    :cond_c
    invoke-virtual {p0, p2}, Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;->setCues(Ljava/util/List;)V

    :cond_f
    return-void
.end method

.method public static synthetic loadDanmaku$default(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function1;ILjava/lang/Object;)V
    .registers 9

    and-int/lit8 p7, p6, 0x8

    const/4 v0, 0x0

    if-eqz p7, :cond_6

    move-object p4, v0

    :cond_6
    and-int/lit8 p6, p6, 0x10

    if-eqz p6, :cond_b

    move-object p5, v0

    .line 594
    :cond_b
    invoke-virtual/range {p0 .. p5}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->loadDanmaku(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function1;)V

    return-void
.end method

.method public static final parseLrc$lambda$0$0(Ljava/lang/String;Lkotlin/text/MatchResult;)Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$LyricLine;
    .registers 11

    invoke-virtual {p1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    .line 1494
    invoke-interface {p1}, Lkotlin/text/MatchResult;->getGroupValues()Ljava/util/List;

    move-result-object v0

    const/4 v1, 0x1

    invoke-interface {v0, v1}, Ljava/util/List;->get(I)Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Ljava/lang/String;

    invoke-static {v0}, Lkotlin/text/StringsKt__StringNumberConversionsKt;->toLongOrNull(Ljava/lang/String;)Ljava/lang/Long;

    move-result-object v0

    const/4 v1, 0x0

    if-eqz v0, :cond_67

    invoke-virtual {v0}, Ljava/lang/Long;->longValue()J

    move-result-wide v2

    .line 1495
    invoke-interface {p1}, Lkotlin/text/MatchResult;->getGroupValues()Ljava/util/List;

    move-result-object v0

    const/4 v4, 0x2

    invoke-interface {v0, v4}, Ljava/util/List;->get(I)Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Ljava/lang/String;

    invoke-static {v0}, Lkotlin/text/StringsKt__StringNumberConversionsKt;->toLongOrNull(Ljava/lang/String;)Ljava/lang/Long;

    move-result-object v0

    if-eqz v0, :cond_67

    invoke-virtual {v0}, Ljava/lang/Long;->longValue()J

    move-result-wide v0

    .line 1496
    invoke-interface {p1}, Lkotlin/text/MatchResult;->getGroupValues()Ljava/util/List;

    move-result-object v5

    const/4 v6, 0x3

    invoke-interface {v5, v6}, Ljava/util/List;->get(I)Ljava/lang/Object;

    move-result-object v5

    check-cast v5, Ljava/lang/String;

    invoke-static {v5}, Lkotlin/text/StringsKt__StringNumberConversionsKt;->toLongOrNull(Ljava/lang/String;)Ljava/lang/Long;

    move-result-object v5

    if-eqz v5, :cond_44

    invoke-virtual {v5}, Ljava/lang/Long;->longValue()J

    move-result-wide v7

    goto :goto_46

    :cond_44
    const-wide/16 v7, 0x0

    .line 1497
    :goto_46
    invoke-interface {p1}, Lkotlin/text/MatchResult;->getGroupValues()Ljava/util/List;

    move-result-object p1

    invoke-interface {p1, v6}, Ljava/util/List;->get(I)Ljava/lang/Object;

    move-result-object p1

    check-cast p1, Ljava/lang/String;

    invoke-virtual {p1}, Ljava/lang/String;->length()I

    move-result p1

    if-gt p1, v4, :cond_59

    const-wide/16 v4, 0xa

    mul-long/2addr v7, v4

    .line 1498
    :cond_59
    new-instance p1, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$LyricLine;

    const-wide/16 v4, 0x3c

    mul-long/2addr v2, v4

    add-long/2addr v2, v0

    const-wide/16 v0, 0x3e8

    mul-long/2addr v2, v0

    add-long/2addr v2, v7

    invoke-direct {p1, v2, v3, p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$LyricLine;-><init>(JLjava/lang/String;)V

    return-object p1

    :cond_67
    return-object v1
.end method

.method public static synthetic setOsd$default(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Ljava/lang/Boolean;Ljava/lang/Boolean;Ljava/lang/Boolean;Ljava/lang/Boolean;ILjava/lang/Object;)V
    .registers 8

    and-int/lit8 p6, p5, 0x1

    const/4 v0, 0x0

    if-eqz p6, :cond_6

    move-object p1, v0

    :cond_6
    and-int/lit8 p6, p5, 0x2

    if-eqz p6, :cond_b

    move-object p2, v0

    :cond_b
    and-int/lit8 p6, p5, 0x4

    if-eqz p6, :cond_10

    move-object p3, v0

    :cond_10
    and-int/lit8 p5, p5, 0x8

    if-eqz p5, :cond_15

    move-object p4, v0

    .line 1654
    :cond_15
    invoke-virtual {p0, p1, p2, p3, p4}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setOsd(Ljava/lang/Boolean;Ljava/lang/Boolean;Ljava/lang/Boolean;Ljava/lang/Boolean;)V

    return-void
.end method

.method public static synthetic shouldCountWatchTime$default(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;IILjava/lang/Object;)Z
    .registers 4

    and-int/lit8 p2, p2, 0x1

    if-eqz p2, :cond_a

    .line 1743
    iget-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {p1}, Lxyz/doikki/videoplayer/player/VideoView;->getCurrentPlayState()I

    move-result p1

    :cond_a
    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->shouldCountWatchTime(I)Z

    move-result p0

    return p0
.end method

.method public static synthetic showLoadedToast$default(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;IZILjava/lang/Object;)V
    .registers 5

    and-int/lit8 p3, p3, 0x2

    if-eqz p3, :cond_5

    const/4 p2, 0x0

    .line 1231
    :cond_5
    invoke-virtual {p0, p1, p2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->showLoadedToast(IZ)V

    return-void
.end method

.method public static synthetic updateWatchTime$default(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;ZZILjava/lang/Object;)V
    .registers 6

    and-int/lit8 p4, p3, 0x1

    const/4 v0, 0x0

    if-eqz p4, :cond_b

    const/4 p1, 0x0

    const/4 p4, 0x1

    .line 1748
    invoke-static {p0, v0, p4, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->shouldCountWatchTime$default(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;IILjava/lang/Object;)Z

    move-result p1

    :cond_b
    and-int/lit8 p3, p3, 0x2

    if-eqz p3, :cond_10

    move p2, v0

    :cond_10
    invoke-virtual {p0, p1, p2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->updateWatchTime(ZZ)V

    return-void
.end method


# virtual methods
.method public final applyAudioOnlyView()V
    .registers 3

    .line 1473
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getAudioOnly()Z

    move-result v1

    if-eqz v1, :cond_a

    const/4 v1, 0x0

    goto :goto_c

    :cond_a
    const/high16 v1, 0x3f800000    # 1.0f

    :goto_c
    invoke-virtual {v0, v1}, Landroid/view/View;->setAlpha(F)V

    .line 1474
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getAudioOnly()Z

    move-result p0

    xor-int/lit8 p0, p0, 0x1

    invoke-virtual {v0, p0}, Lcom/github/tvbox/osc/player/MyVideoView;->setRenderViewVisible(Z)V

    return-void
.end method

.method public final applyBoost(Z)V
    .registers 3

    .line 1648
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getBoostActive()Z

    move-result v0

    if-ne p1, v0, :cond_7

    return-void

    .line 1649
    :cond_7
    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setBoostActive(Z)V

    .line 1650
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->applyPlaybackSpeed()V

    if-eqz p1, :cond_25

    .line 1651
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getLongPressSpeed()F

    move-result p1

    new-instance v0, Ljava/lang/StringBuilder;

    invoke-direct {v0}, Ljava/lang/StringBuilder;-><init>()V

    invoke-virtual {v0, p1}, Ljava/lang/StringBuilder;->append(F)Ljava/lang/StringBuilder;

    const-string p1, "x \u5feb\u8fdb\u4e2d"

    invoke-virtual {v0, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p1

    goto :goto_27

    :cond_25
    const-string p1, ""

    :goto_27
    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setMessage(Ljava/lang/String;)V

    return-void
.end method

.method public final applyDanmakuOffset(Ljava/lang/String;)Ljava/lang/String;
    .registers 7

    .line 1128
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getDanmakuOffsetMs()J

    move-result-wide v0

    const-wide/16 v2, 0x0

    cmp-long p0, v0, v2

    if-eqz p0, :cond_2f

    const/4 p0, 0x2

    const/4 v2, 0x0

    .line 1129
    const-string v3, "<d "

    const/4 v4, 0x0

    invoke-static {p1, v3, v4, p0, v2}, Lkotlin/text/StringsKt__StringsKt;->contains$default(Ljava/lang/CharSequence;Ljava/lang/CharSequence;ZILjava/lang/Object;)Z

    move-result p0

    if-nez p0, :cond_16

    goto :goto_2f

    :cond_16
    neg-long v0, v0

    long-to-double v0, v0

    const-wide v2, 0x408f400000000000L    # 1000.0

    div-double/2addr v0, v2

    .line 1131
    new-instance p0, Lkotlin/text/Regex;

    const-string v2, "<d p=\"([0-9.]+),"

    invoke-direct {p0, v2}, Lkotlin/text/Regex;-><init>(Ljava/lang/String;)V

    new-instance v2, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$2ee7c17d6c3a1ce39ed59f44dd6ee2f5;

    invoke-direct {v2, v0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$2ee7c17d6c3a1ce39ed59f44dd6ee2f5;-><init>(D)V

    invoke-virtual {p0, p1, v2}, Lkotlin/text/Regex;->replace(Ljava/lang/CharSequence;Lkotlin/jvm/functions/Function1;)Ljava/lang/String;

    move-result-object p0

    return-object p0

    :cond_2f
    :goto_2f
    return-object p1
.end method

.method public final applyFlip()V
    .registers 3

    .line 1461
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getFlipY()Z

    move-result v1

    if-eqz v1, :cond_b

    const/high16 v1, 0x43340000    # 180.0f

    goto :goto_c

    :cond_b
    const/4 v1, 0x0

    :goto_c
    invoke-virtual {v0, v1}, Lxyz/doikki/videoplayer/player/VideoView;->setRotation(F)V

    .line 1462
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getMirrored()Z

    move-result v1

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getFlipY()Z

    move-result p0

    if-eq v1, p0, :cond_1d

    const/4 p0, 0x1

    goto :goto_1e

    :cond_1d
    const/4 p0, 0x0

    :goto_1e
    invoke-virtual {v0, p0}, Lxyz/doikki/videoplayer/player/VideoView;->setMirrorRotation(Z)V

    return-void
.end method

.method public final applyPlaybackSpeed()V
    .registers 3

    .line 745
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getBoostActive()Z

    move-result v1

    if-eqz v1, :cond_d

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getLongPressSpeed()F

    move-result p0

    goto :goto_11

    :cond_d
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSpeed()F

    move-result p0

    :goto_11
    invoke-virtual {v0, p0}, Lcom/github/tvbox/osc/player/MyVideoView;->setSpeed(F)V

    return-void
.end method

.method public final applyPushedDanmaku(Ljava/lang/String;)Z
    .registers 14

    invoke-virtual {p1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    .line 1094
    invoke-static {p1}, Lkotlin/text/StringsKt__StringsKt;->isBlank(Ljava/lang/CharSequence;)Z

    move-result v0

    const/4 v1, 0x0

    if-eqz v0, :cond_b

    return v1

    .line 1095
    :cond_b
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    if-nez v0, :cond_10

    return v1

    .line 1096
    :cond_10
    invoke-virtual {v0, p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->setDanmaku(Ljava/lang/String;)V

    .line 1097
    const-string v0, "t4_danmaku_url"

    invoke-static {v0, p1}, Lcom/orhanobut/hawk/Hawk;->put(Ljava/lang/String;Ljava/lang/Object;)Z

    const/4 v0, 0x1

    .line 1098
    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setDanmakuOn(Z)V

    .line 1099
    invoke-static {v0}, Lcom/github/tvbox/osc/util/DanmuHelper;->setOpen(Z)V

    .line 1100
    sget-object v1, Lcom/github/tvbox/osc/mobile/ui/player/DanmakuToast;->INSTANCE:Lcom/github/tvbox/osc/mobile/ui/player/DanmakuToast;

    iget-object v2, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->appContext:Landroid/content/Context;

    invoke-virtual {v2}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    const-string v3, "\u6b63\u5728\u52a0\u8f7d\u5f39\u5e55..."

    invoke-virtual {v1, v2, v3}, Lcom/github/tvbox/osc/mobile/ui/player/DanmakuToast;->show(Landroid/content/Context;Ljava/lang/String;)V

    .line 1103
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getTitle()Ljava/lang/String;

    move-result-object v1

    const/4 v2, 0x2

    const-string v3, " \u00b7 "

    const/4 v4, 0x0

    invoke-static {v1, v3, v4, v2, v4}, Lkotlin/text/StringsKt__StringsKt;->substringBefore$default(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;ILjava/lang/Object;)Ljava/lang/String;

    move-result-object v1

    invoke-static {v1}, Lkotlin/text/StringsKt__StringsKt;->trim(Ljava/lang/CharSequence;)Ljava/lang/CharSequence;

    move-result-object v1

    invoke-virtual {v1}, Ljava/lang/Object;->toString()Ljava/lang/String;

    move-result-object v6

    .line 1104
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getTitle()Ljava/lang/String;

    move-result-object v1

    const-string v2, ""

    invoke-static {v1, v3, v2}, Lkotlin/text/StringsKt__StringsKt;->substringAfter(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;

    move-result-object v1

    invoke-static {v1}, Lkotlin/text/StringsKt__StringsKt;->trim(Ljava/lang/CharSequence;)Ljava/lang/CharSequence;

    move-result-object v1

    invoke-virtual {v1}, Ljava/lang/Object;->toString()Ljava/lang/String;

    move-result-object v7

    .line 1101
    new-instance v9, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$4242393144b8a368112627b792a82a70;

    invoke-direct {v9, p0}, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$4242393144b8a368112627b792a82a70;-><init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V

    const/16 v10, 0x8

    const/4 v11, 0x0

    const/4 v8, 0x0

    move-object v4, p0

    move-object v5, p1

    invoke-static/range {v4 .. v11}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->loadDanmaku$default(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function1;ILjava/lang/Object;)V

    return v0
.end method

.method public final applySubtitleColor(I)V
    .registers 4

    const/4 v0, 0x0

    const/4 v1, 0x2

    .line 858
    invoke-static {p1, v0, v1}, Lkotlin/ranges/RangesKt___RangesKt;->coerceIn(III)I

    move-result p1

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setSubtitleColor(I)V

    .line 859
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSubtitleColor()I

    move-result p1

    invoke-static {p1}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object p1

    const-string v0, "mobile_sub_color"

    invoke-static {v0, p1}, Lcom/orhanobut/hawk/Hawk;->put(Ljava/lang/String;Ljava/lang/Object;)Z

    .line 860
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSubtitleColor()I

    move-result p1

    const/4 v0, 0x1

    if-eq p1, v0, :cond_28

    if-eq p1, v1, :cond_21

    const/4 p1, -0x1

    goto :goto_2e

    .line 862
    :cond_21
    const-string p1, "#FFB6C1"

    invoke-static {p1}, Landroid/graphics/Color;->parseColor(Ljava/lang/String;)I

    move-result p1

    goto :goto_2e

    .line 861
    :cond_28
    const-string p1, "#FFE873"

    invoke-static {p1}, Landroid/graphics/Color;->parseColor(Ljava/lang/String;)I

    move-result p1

    .line 865
    :goto_2e
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleView:Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;

    invoke-virtual {v0, p1}, Landroid/widget/TextView;->setTextColor(I)V

    .line 866
    iput p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleColorValue:I

    .line 867
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->exoSubtitleView:Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSubtitleStroke()Ljava/lang/Boolean;

    move-result-object p0

    invoke-virtual {p0}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    invoke-virtual {p0}, Ljava/lang/Boolean;->booleanValue()Z

    move-result p0

    invoke-virtual {v0, p1, p0}, Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;->setSubtitleStyle(IZ)V

    return-void
.end method

.method public final applySubtitleOffset(IZ)V
    .registers 5

    const/4 v0, 0x0

    const/16 v1, 0x3c

    .line 844
    invoke-static {p1, v0, v1}, Lkotlin/ranges/RangesKt___RangesKt;->coerceIn(III)I

    move-result p1

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setSubtitleOffsetPercent(I)V

    if-eqz p2, :cond_19

    .line 845
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSubtitleOffsetPercent()I

    move-result p1

    invoke-static {p1}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object p1

    const-string p2, "mobile_sub_offset_percent"

    invoke-static {p2, p1}, Lcom/orhanobut/hawk/Hawk;->put(Ljava/lang/String;Ljava/lang/Object;)Z

    .line 846
    :cond_19
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->layoutExternalSubtitle()V

    .line 847
    iget-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->exoSubtitleView:Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSubtitleOffsetPercent()I

    move-result p0

    invoke-virtual {p1, p0}, Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;->setSubtitleOffset(I)V

    return-void
.end method

.method public final autoMatchDanmaku(Lcom/github/tvbox/osc/mobile/data/PlayRequest;Z)V
    .registers 15

    if-nez p2, :cond_d

    .line 1156
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getDanmaku()Ljava/lang/String;

    move-result-object v0

    invoke-static {v0}, Lkotlin/text/StringsKt__StringsKt;->isBlank(Ljava/lang/CharSequence;)Z

    move-result v0

    if-nez v0, :cond_d

    goto :goto_51

    .line 1157
    :cond_d
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getTitle()Ljava/lang/String;

    move-result-object v0

    const/4 v2, 0x2

    const-string v3, " \u00b7 "

    const/4 v4, 0x0

    invoke-static {v0, v3, v4, v2, v4}, Lkotlin/text/StringsKt__StringsKt;->substringBefore$default(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;ILjava/lang/Object;)Ljava/lang/String;

    move-result-object v0

    invoke-static {v0}, Lkotlin/text/StringsKt__StringsKt;->trim(Ljava/lang/CharSequence;)Ljava/lang/CharSequence;

    move-result-object v0

    invoke-virtual {v0}, Ljava/lang/Object;->toString()Ljava/lang/String;

    move-result-object v2

    .line 1158
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getTitle()Ljava/lang/String;

    move-result-object v0

    const-string v4, ""

    invoke-static {v0, v3, v4}, Lkotlin/text/StringsKt__StringsKt;->substringAfter(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;

    move-result-object v0

    invoke-static {v0}, Lkotlin/text/StringsKt__StringsKt;->trim(Ljava/lang/CharSequence;)Ljava/lang/CharSequence;

    move-result-object v0

    invoke-virtual {v0}, Ljava/lang/Object;->toString()Ljava/lang/String;

    move-result-object v3

    .line 1159
    invoke-static {v2}, Lkotlin/text/StringsKt__StringsKt;->isBlank(Ljava/lang/CharSequence;)Z

    move-result v0

    if-eqz v0, :cond_3a

    goto :goto_51

    .line 1161
    :cond_3a
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getUrl()Ljava/lang/String;

    move-result-object v0

    invoke-static {v0}, Lkotlin/text/StringsKt__StringsKt;->isBlank(Ljava/lang/CharSequence;)Z

    move-result v4

    if-eqz v4, :cond_48

    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getTitle()Ljava/lang/String;

    move-result-object v0

    :cond_48
    move-object v5, v0

    .line 1162
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->autoMatchKey:Ljava/lang/String;

    invoke-static {v0, v5}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z

    move-result v0

    if-eqz v0, :cond_52

    :goto_51
    return-void

    .line 1163
    :cond_52
    iput-object v5, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->autoMatchKey:Ljava/lang/String;

    .line 1164
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getTitle()Ljava/lang/String;

    move-result-object v0

    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getUrl()Ljava/lang/String;

    move-result-object v4

    new-instance v6, Ljava/lang/StringBuilder;

    const-string v7, "start title="

    invoke-direct {v6, v7}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v6, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const-string v0, " url="

    invoke-virtual {v6, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v6, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v6}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v0

    const-string v4, "DanmakuAuto"

    invoke-static {v4, v0}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I

    .line 1166
    sget-object v0, Lcom/github/tvbox/osc/mobile/node/NodeJsSpiderService;->INSTANCE:Lcom/github/tvbox/osc/mobile/node/NodeJsSpiderService;

    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/node/NodeJsSpiderService;->danmuSearchUrl()Ljava/lang/String;

    move-result-object v0

    .line 1167
    new-instance v6, Ljava/lang/StringBuilder;

    const-string v7, "node danmuSearchUrl="

    invoke-direct {v6, v7}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v6, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v6}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v6

    invoke-static {v4, v6}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I

    if-eqz v0, :cond_ab

    .line 1168
    invoke-static {v0}, Lkotlin/text/StringsKt__StringsKt;->isBlank(Ljava/lang/CharSequence;)Z

    move-result v0

    if-eqz v0, :cond_97

    goto :goto_ab

    .line 1169
    :cond_97
    iget-object v7, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->ioScope:Lkotlinx/coroutines/CoroutineScope;

    new-instance v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$autoMatchDanmaku$1;

    const/4 v6, 0x0

    move-object v1, p0

    move-object v4, p1

    invoke-direct/range {v0 .. v6}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$autoMatchDanmaku$1;-><init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Ljava/lang/String;Ljava/lang/String;Lcom/github/tvbox/osc/mobile/data/PlayRequest;Ljava/lang/String;Lkotlin/coroutines/Continuation;)V

    const/4 v10, 0x3

    const/4 v11, 0x0

    move-object v6, v7

    const/4 v7, 0x0

    const/4 v8, 0x0

    move-object v9, v0

    invoke-static/range {v6 .. v11}, Lkotlinx/coroutines/BuildersKt;->launch$default(Lkotlinx/coroutines/CoroutineScope;Lkotlin/coroutines/CoroutineContext;Lkotlinx/coroutines/CoroutineStart;Lkotlin/jvm/functions/Function2;ILjava/lang/Object;)Lkotlinx/coroutines/Job;

    return-void

    .line 1182
    :cond_ab
    :goto_ab
    invoke-virtual {p0, p1, v5}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->autoMatchShellDanmaku(Lcom/github/tvbox/osc/mobile/data/PlayRequest;Ljava/lang/String;)V

    return-void
.end method

.method public final autoMatchShellDanmaku(Lcom/github/tvbox/osc/mobile/data/PlayRequest;Ljava/lang/String;)V
    .registers 7

    .line 1186
    invoke-static {}, Lcom/github/tvbox/osc/api/DanmakuApi;->canSearch()Z

    move-result v0

    if-nez v0, :cond_7

    return-void

    .line 1187
    :cond_7
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getTitle()Ljava/lang/String;

    move-result-object v0

    const/4 v1, 0x2

    const-string v2, " \u00b7 "

    const/4 v3, 0x0

    invoke-static {v0, v2, v3, v1, v3}, Lkotlin/text/StringsKt__StringsKt;->substringBefore$default(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;ILjava/lang/Object;)Ljava/lang/String;

    move-result-object v0

    invoke-static {v0}, Lkotlin/text/StringsKt__StringsKt;->trim(Ljava/lang/CharSequence;)Ljava/lang/CharSequence;

    move-result-object v0

    invoke-virtual {v0}, Ljava/lang/Object;->toString()Ljava/lang/String;

    move-result-object v0

    .line 1188
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getTitle()Ljava/lang/String;

    move-result-object v1

    const-string v3, ""

    invoke-static {v1, v2, v3}, Lkotlin/text/StringsKt__StringsKt;->substringAfter(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;

    move-result-object v1

    invoke-virtual {p0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->episodeQuery(Ljava/lang/String;)Ljava/lang/String;

    move-result-object v1

    new-instance v2, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$autoMatchShellDanmaku$1;

    invoke-direct {v2, p0, p1, p2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$autoMatchShellDanmaku$1;-><init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Lcom/github/tvbox/osc/mobile/data/PlayRequest;Ljava/lang/String;)V

    invoke-static {v0, v1, v2}, Lcom/github/tvbox/osc/api/DanmakuApi;->search(Ljava/lang/String;Ljava/lang/String;Lcom/github/tvbox/osc/api/DanmakuApi$SearchCallback;)V

    return-void
.end method

.method public final beanSelected(Ljava/util/List;)Z
    .registers 3

    const/4 p0, 0x0

    if-eqz p1, :cond_a

    .line 2091
    invoke-interface {p1}, Ljava/util/Collection;->isEmpty()Z

    move-result v0

    if-eqz v0, :cond_a

    return p0

    .line 2092
    :cond_a
    invoke-interface {p1}, Ljava/lang/Iterable;->iterator()Ljava/util/Iterator;

    move-result-object p1

    :cond_e
    invoke-interface {p1}, Ljava/util/Iterator;->hasNext()Z

    move-result v0

    if-eqz v0, :cond_1f

    invoke-interface {p1}, Ljava/util/Iterator;->next()Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Lcom/github/tvbox/osc/player/TrackInfoBean;

    .line 1280
    iget-boolean v0, v0, Lcom/github/tvbox/osc/player/TrackInfoBean;->selected:Z

    if-eqz v0, :cond_e

    const/4 p0, 0x1

    :cond_1f
    return p0
.end method

.method public final bindSubtitle()V
    .registers 9

    invoke-direct {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->bindMpvTracks()V

    .line 1283
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lcom/github/tvbox/osc/player/MyVideoView;->getMediaPlayer()Lxyz/doikki/videoplayer/player/AbstractPlayer;

    move-result-object v0

    if-nez v0, :cond_9

    return-void

    .line 1284
    :cond_9
    iget-object v1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->boundSubtitlePlayer:Ljava/lang/Object;

    const/4 v2, 0x0

    const/4 v3, 0x1

    if-eq v1, v0, :cond_11

    move v1, v3

    goto :goto_12

    :cond_11
    move v1, v2

    .line 1285
    :goto_12
    iput-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->boundSubtitlePlayer:Ljava/lang/Object;

    .line 1286
    iget-object v4, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleView:Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;

    invoke-virtual {v4, v0}, Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;->bindToMediaPlayer(Lxyz/doikki/videoplayer/player/AbstractPlayer;)V

    .line 1287
    iget-object v4, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    if-eqz v4, :cond_22

    invoke-virtual {v4}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getSubtitle()Ljava/lang/String;

    move-result-object v4

    goto :goto_23

    :cond_22
    const/4 v4, 0x0

    :goto_23
    if-nez v4, :cond_27

    const-string v4, ""

    .line 1288
    :cond_27
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getMedia3Available()Z

    move-result v5

    if-eqz v5, :cond_39

    instance-of v5, v0, Lcom/github/tvbox/osc/player/ExoPlayer;

    if-eqz v5, :cond_39

    invoke-virtual {p0, v4}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->isPgsSubtitle(Ljava/lang/String;)Z

    move-result v5

    if-eqz v5, :cond_39

    move v5, v3

    goto :goto_3a

    :cond_39
    move v5, v2

    .line 1289
    :goto_3a
    invoke-static {v4}, Lkotlin/text/StringsKt__StringsKt;->isBlank(Ljava/lang/CharSequence;)Z

    move-result v6

    if-nez v6, :cond_57

    if-nez v5, :cond_57

    .line 1290
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->exoSubtitleView:Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;

    const/16 v1, 0x8

    invoke-virtual {v0, v1}, Landroid/view/View;->setVisibility(I)V

    .line 1291
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleView:Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;

    invoke-virtual {v0, v4}, Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;->setSubtitlePath(Ljava/lang/String;)V

    .line 1292
    invoke-virtual {p0, v3}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setSubtitleOn(Z)V

    .line 1293
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleView:Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;

    invoke-virtual {p0, v2}, Landroid/view/View;->setVisibility(I)V

    return-void

    .line 1296
    :cond_57
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getIjkAvailable()Z

    move-result v6

    if-eqz v6, :cond_6c

    instance-of v6, v0, Lcom/github/tvbox/osc/player/IjkMediaPlayer;

    if-eqz v6, :cond_6c

    .line 1297
    move-object v6, v0

    check-cast v6, Lcom/github/tvbox/osc/player/IjkMediaPlayer;

    new-instance v7, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$4e8ed5f1f3a4dd74a463303666e14870;

    invoke-direct {v7, p0}, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$4e8ed5f1f3a4dd74a463303666e14870;-><init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V

    invoke-virtual {v6, v7}, Lcom/github/tvbox/osc/player/IjkMediaPlayer;->setOnTimedTextListener(Ltv/danmaku/ijk/media/player/IMediaPlayer$OnTimedTextListener;)V

    .line 1306
    :cond_6c
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getMedia3Available()Z

    move-result v6

    if-eqz v6, :cond_8f

    instance-of v6, v0, Lcom/github/tvbox/osc/player/ExoPlayer;

    if-eqz v6, :cond_8f

    .line 1307
    iget v6, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleGeneration:I

    .line 1308
    check-cast v0, Lcom/github/tvbox/osc/player/ExoPlayer;

    new-instance v7, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$ff11ee9fc2f91366212812022a99a3fc;

    invoke-direct {v7, p0, v6}, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$ff11ee9fc2f91366212812022a99a3fc;-><init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;I)V

    invoke-virtual {v0, v7}, Lcom/github/tvbox/osc/player/ExoPlayer;->setOnCuesListener(Lcom/github/tvbox/osc/player/ExoPlayer$OnCuesListener;)V

    .line 1313
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSubtitleDelay()J

    move-result-wide v6

    long-to-int v6, v6

    invoke-virtual {v0, v6}, Lcom/github/tvbox/osc/player/ExoPlayer;->setInternalSubtitleDelay(I)V

    if-eqz v5, :cond_8f

    .line 1314
    invoke-virtual {v0, v4}, Lxyz/doikki/videoplayer/exo/ExoMediaPlayer;->setExternalPgsSubtitle(Ljava/lang/String;)V

    .line 1316
    :cond_8f
    sget-object v0, Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;->Subtitle:Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;

    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->tracks(Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;)Ljava/util/List;

    move-result-object v0

    invoke-interface {v0}, Ljava/util/Collection;->isEmpty()Z

    move-result v0

    if-eqz v1, :cond_a3

    if-eqz v0, :cond_9f

    if-eqz v5, :cond_a0

    :cond_9f
    move v2, v3

    .line 1317
    :cond_a0
    invoke-virtual {p0, v2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setSubtitleOn(Z)V

    .line 1318
    :cond_a3
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->updateSubtitleVisibility()V

    return-void
.end method

.method public final castVideo()Lcom/github/tvbox/osc/dlna/CastVideo;
    .registers 10

    .line 888
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    const/4 v1, 0x0

    if-nez v0, :cond_6

    return-object v1

    .line 889
    :cond_6
    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getUrl()Ljava/lang/String;

    move-result-object v2

    invoke-static {v2}, Lkotlin/text/StringsKt__StringsKt;->isBlank(Ljava/lang/CharSequence;)Z

    move-result v2

    if-eqz v2, :cond_11

    return-object v1

    .line 890
    :cond_11
    new-instance v3, Lcom/github/tvbox/osc/dlna/CastVideo;

    .line 891
    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getUrl()Ljava/lang/String;

    move-result-object v4

    .line 892
    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getTitle()Ljava/lang/String;

    move-result-object v5

    .line 893
    new-instance v6, Ljava/util/HashMap;

    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getHeaders()Ljava/util/Map;

    move-result-object v0

    invoke-direct {v6, v0}, Ljava/util/HashMap;-><init>(Ljava/util/Map;)V

    .line 894
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {p0}, Lcom/github/tvbox/osc/player/MyVideoView;->getCurrentPosition()J

    move-result-wide v7

    .line 890
    invoke-direct/range {v3 .. v8}, Lcom/github/tvbox/osc/dlna/CastVideo;-><init>(Ljava/lang/String;Ljava/lang/String;Ljava/util/HashMap;J)V

    return-object v3
.end method

.method public final clearMessage()V
    .registers 2

    .line 1239
    const-string v0, ""

    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setMessage(Ljava/lang/String;)V

    return-void
.end method

.method public final clearSubtitleOutput()V
    .registers 4

    .line 1332
    iget v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleGeneration:I

    add-int/lit8 v0, v0, 0x1

    iput v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleGeneration:I

    const/4 v0, 0x0

    .line 1333
    iput-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->boundSubtitlePlayer:Ljava/lang/Object;

    .line 1334
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->exoSubtitleView:Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;

    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;->clear()V

    .line 1335
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->exoSubtitleView:Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;

    const/16 v1, 0x8

    invoke-virtual {v0, v1}, Landroid/view/View;->setVisibility(I)V

    .line 1336
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleView:Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;

    const-string v2, ""

    invoke-virtual {v0, v2}, Landroid/widget/TextView;->setText(Ljava/lang/CharSequence;)V

    .line 1337
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleView:Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;

    invoke-virtual {p0, v1}, Landroid/view/View;->setVisibility(I)V

    return-void
.end method

.method public final commitDanmakuSettings(IFFFI)V
    .registers 6

    .line 959
    invoke-static {p1}, Lcom/github/tvbox/osc/util/DanmuHelper;->setMaxLine(I)V

    .line 960
    invoke-static {p2}, Lcom/github/tvbox/osc/util/DanmuHelper;->setSizeScale(F)V

    .line 961
    invoke-static {p3}, Lcom/github/tvbox/osc/util/DanmuHelper;->setSpeed(F)V

    .line 962
    invoke-static {p4}, Lcom/github/tvbox/osc/util/DanmuHelper;->setAlpha(F)V

    .line 963
    invoke-static {p5}, Lcom/github/tvbox/osc/util/DanmuHelper;->setStroke(I)V

    .line 964
    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setDanmakuLines(I)V

    .line 965
    invoke-virtual {p0, p2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setDanmakuScale(F)V

    .line 966
    invoke-virtual {p0, p3}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setDanmakuSpeed(F)V

    .line 967
    invoke-virtual {p0, p4}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setDanmakuAlpha(F)V

    .line 968
    invoke-virtual {p0, p5}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setDanmakuStroke(I)V

    return-void
.end method

.method public final connectWsDanmaku(Ljava/lang/String;)V
    .registers 12

    .line 671
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->appContext:Landroid/content/Context;

    .line 672
    iget-object v1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->wsDanmaku:Lcom/github/tvbox/osc/mobile/ui/player/WsDanmakuService;

    if-nez v1, :cond_1a

    .line 673
    new-instance v1, Lcom/github/tvbox/osc/mobile/ui/player/WsDanmakuService;

    .line 674
    invoke-virtual {v0}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    .line 673
    new-instance v2, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$afb645d0a6cbce7ce6fe4589b7a5010a;

    invoke-direct {v2, p0}, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$afb645d0a6cbce7ce6fe4589b7a5010a;-><init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V

    new-instance v3, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$aa3269ba4200278593960158849b8082;

    invoke-direct {v3, p0}, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$aa3269ba4200278593960158849b8082;-><init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V

    invoke-direct {v1, v0, v2, v3}, Lcom/github/tvbox/osc/mobile/ui/player/WsDanmakuService;-><init>(Landroid/content/Context;Lkotlin/jvm/functions/Function4;Lkotlin/jvm/functions/Function0;)V

    iput-object v1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->wsDanmaku:Lcom/github/tvbox/osc/mobile/ui/player/WsDanmakuService;

    :cond_1a
    move-object v4, v1

    if-eqz v4, :cond_25

    const/4 v8, 0x6

    const/4 v9, 0x0

    const/4 v6, 0x0

    const/4 v7, 0x0

    move-object v5, p1

    .line 681
    invoke-static/range {v4 .. v9}, Lcom/github/tvbox/osc/mobile/ui/player/WsDanmakuService;->connect$default(Lcom/github/tvbox/osc/mobile/ui/player/WsDanmakuService;Ljava/lang/String;Ljava/lang/String;ZILjava/lang/Object;)V

    .line 682
    :cond_25
    invoke-static {}, Lcom/github/tvbox/osc/util/DanmuHelper;->isOpen()Z

    move-result p1

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setDanmakuOn(Z)V

    return-void
.end method

.method public final diagnosticReport()Ljava/lang/String;
    .registers 12

    .line 1690
    const-string v0, "\u672a\u77e5"

    iget-object v1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v1}, Lcom/github/tvbox/osc/player/MyVideoView;->getMediaPlayer()Lxyz/doikki/videoplayer/player/AbstractPlayer;

    move-result-object v1

    .line 1691
    new-instance v2, Ljava/lang/StringBuilder;

    const-string v3, "\u3010\u8bbe\u5907\u3011"

    invoke-direct {v2, v3}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    .line 1693
    sget-object v3, Landroid/os/Build;->MANUFACTURER:Ljava/lang/String;

    invoke-virtual {v2, v3}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const/16 v3, 0x20

    invoke-virtual {v2, v3}, Ljava/lang/StringBuilder;->append(C)Ljava/lang/StringBuilder;

    sget-object v3, Landroid/os/Build;->MODEL:Ljava/lang/String;

    invoke-virtual {v2, v3}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    .line 1694
    const-string v3, "\uff0cAndroid "

    invoke-virtual {v2, v3}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    sget-object v3, Landroid/os/Build$VERSION;->RELEASE:Ljava/lang/String;

    invoke-virtual {v2, v3}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    .line 1695
    const-string v3, "\uff08API "

    invoke-virtual {v2, v3}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    sget v3, Landroid/os/Build$VERSION;->SDK_INT:I

    invoke-virtual {v2, v3}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    const-string v3, "\uff09\uff0c\u82af\u7247 "

    invoke-virtual {v2, v3}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    .line 1696
    sget-object v3, Landroid/os/Build;->HARDWARE:Ljava/lang/String;

    invoke-virtual {v2, v3}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const-string v3, "\n\u3010\u5e94\u7528\u7248\u672c\u3011"

    invoke-virtual {v2, v3}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const/4 v3, 0x0

    .line 1699
    :try_start_42
    invoke-static {}, Lcom/github/tvbox/osc/base/App;->getInstance()Lcom/github/tvbox/osc/base/App;

    move-result-object v4

    invoke-virtual {v4}, Landroid/content/Context;->getPackageManager()Landroid/content/pm/PackageManager;

    move-result-object v4

    .line 1700
    invoke-static {}, Lcom/github/tvbox/osc/base/App;->getInstance()Lcom/github/tvbox/osc/base/App;

    move-result-object v5

    invoke-virtual {v5}, Landroid/content/Context;->getPackageName()Ljava/lang/String;

    move-result-object v5

    .line 1701
    invoke-virtual {v4, v5, v3}, Landroid/content/pm/PackageManager;->getPackageInfo(Ljava/lang/String;I)Landroid/content/pm/PackageInfo;

    move-result-object v4

    iget-object v5, v4, Landroid/content/pm/PackageInfo;->versionName:Ljava/lang/String;

    invoke-static {v4}, Lcom/github/tvbox/osc/mobile/plugins/manager/$$ExternalSynthetic$kp$131829606e32b2f3ac03913c9753ccc3;->m(Landroid/content/pm/PackageInfo;)J

    move-result-wide v6

    new-instance v4, Ljava/lang/StringBuilder;

    invoke-direct {v4}, Ljava/lang/StringBuilder;-><init>()V

    invoke-virtual {v4, v5}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const-string v5, " ("

    invoke-virtual {v4, v5}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v4, v6, v7}, Ljava/lang/StringBuilder;->append(J)Ljava/lang/StringBuilder;

    const-string v5, ")"

    invoke-virtual {v4, v5}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v4}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v4
    :try_end_75
    .catch Ljava/lang/Exception; {:try_start_42 .. :try_end_75} :catch_76

    goto :goto_77

    :catch_76
    move-object v4, v0

    .line 1698
    :goto_77
    invoke-virtual {v2, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    .line 1703
    const-string v4, "\n\u3010\u64ad\u653e\u5185\u6838\u3011"

    invoke-virtual {v2, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    .line 1704
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getEngine()I

    move-result v4

    const/4 v5, 0x1

    if-ne v4, v5, :cond_89

    const-string v4, "IJK"

    goto :goto_92

    :cond_89
    add-int/lit8 v4, v4, -0x3

    if-nez v4, :cond_90

    const-string v4, "MPV"

    goto :goto_92

    :cond_90
    const-string v4, "EXO"

    :goto_92
    invoke-virtual {v2, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    .line 1706
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getMedia3Available()Z

    move-result v4

    const/4 v6, 0x2

    if-eqz v4, :cond_d2

    instance-of v4, v1, Lcom/github/tvbox/osc/player/ExoPlayer;

    if-eqz v4, :cond_d2

    .line 1707
    const-string v4, "\uff0c\u97f3\u9891\u89e3\u7801 "

    invoke-virtual {v2, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-object v4, v1

    check-cast v4, Lcom/github/tvbox/osc/player/ExoPlayer;

    invoke-virtual {v4}, Lxyz/doikki/videoplayer/exo/ExoMediaPlayer;->describeAudioDecodeMode()Ljava/lang/String;

    move-result-object v4

    invoke-virtual {v2, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    .line 1708
    const-string v4, "\uff0c\u89c6\u9891\u89e3\u7801 "

    invoke-virtual {v2, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    .line 1709
    const-string v4, "mobile_exo_video_decode"

    invoke-static {v3}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v7

    invoke-static {v4, v7}, Lcom/orhanobut/hawk/Hawk;->get(Ljava/lang/String;Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v4

    check-cast v4, Ljava/lang/Integer;

    if-nez v4, :cond_c3

    goto :goto_cc

    .line 1710
    :cond_c3
    invoke-virtual {v4}, Ljava/lang/Integer;->intValue()I

    move-result v4

    if-ne v4, v6, :cond_cc

    const-string v4, "\u8f6f\u89e3"

    goto :goto_ce

    :cond_cc
    :goto_cc
    const-string v4, "\u81ea\u52a8"

    .line 1709
    :goto_ce
    invoke-virtual {v2, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    goto :goto_e1

    .line 1712
    :cond_d2
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getIjkAvailable()Z

    move-result v4

    if-eqz v4, :cond_e1

    instance-of v4, v1, Lcom/github/tvbox/osc/player/IjkMediaPlayer;

    if-eqz v4, :cond_e1

    const-string v4, "\uff08IJK\uff09"

    invoke-virtual {v2, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    .line 1714
    :cond_e1
    :goto_e1
    const-string v4, "\n\u3010\u5f71\u7247\u3011"

    invoke-virtual {v2, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    .line 1715
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getTitle()Ljava/lang/String;

    move-result-object v4

    invoke-virtual {v2, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const-string v4, "\n\u3010\u753b\u9762\u3011"

    invoke-virtual {v2, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    .line 1717
    iget-object v4, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v4}, Lcom/github/tvbox/osc/player/MyVideoView;->getVideoSize()[I

    move-result-object v4

    if-eqz v4, :cond_10d

    .line 1718
    array-length v7, v4

    if-lt v7, v6, :cond_10d

    aget v0, v4, v3

    invoke-virtual {v2, v0}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    const/16 v0, 0x78

    invoke-virtual {v2, v0}, Ljava/lang/StringBuilder;->append(C)Ljava/lang/StringBuilder;

    aget v0, v4, v5

    invoke-virtual {v2, v0}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    goto :goto_110

    :cond_10d
    invoke-virtual {v2, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    .line 1719
    :goto_110
    const-string v0, "\uff0c\u500d\u901f "

    invoke-virtual {v2, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSpeed()F

    move-result v0

    invoke-static {v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerHostKt;->formatSpeedLabel(F)Ljava/lang/String;

    move-result-object v0

    invoke-virtual {v2, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const/16 v0, 0xa

    invoke-virtual {v2, v0}, Ljava/lang/StringBuilder;->append(C)Ljava/lang/StringBuilder;

    .line 1720
    sget-object v4, Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;->Audio:Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;

    sget-object v7, Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;->Video:Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;

    sget-object v8, Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;->Subtitle:Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;

    filled-new-array {v4, v7, v8}, [Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;

    move-result-object v4

    invoke-static {v4}, Lkotlin/collections/CollectionsKt__CollectionsKt;->listOf([Ljava/lang/Object;)Ljava/util/List;

    move-result-object v4

    invoke-interface {v4}, Ljava/util/List;->iterator()Ljava/util/Iterator;

    move-result-object v4

    :goto_137
    invoke-interface {v4}, Ljava/util/Iterator;->hasNext()Z

    move-result v7

    if-eqz v7, :cond_1b0

    invoke-interface {v4}, Ljava/util/Iterator;->next()Ljava/lang/Object;

    move-result-object v7

    check-cast v7, Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;

    .line 1721
    invoke-virtual {p0, v7}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->tracks(Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;)Ljava/util/List;

    move-result-object v8

    .line 1722
    const-string v9, "\u3010"

    invoke-virtual {v2, v9}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    sget-object v9, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$WhenMappings;->$EnumSwitchMapping$0:[I

    invoke-virtual {v7}, Ljava/lang/Enum;->ordinal()I

    move-result v7

    aget v7, v9, v7

    if-eq v7, v5, :cond_166

    if-eq v7, v6, :cond_163

    const/4 v9, 0x3

    if-ne v7, v9, :cond_15e

    .line 1723
    const-string v7, "\u5b57\u5e55"

    goto :goto_168

    .line 1722
    :cond_15e
    invoke-static {}, Lcoil3/decode/$$ExternalSynthetic$kp$0d87bc35dd6ce3ec719220cc7fd64673;->m()V

    const/4 p0, 0x0

    return-object p0

    .line 1723
    :cond_163
    const-string v7, "\u89c6\u8f68"

    goto :goto_168

    :cond_166
    const-string v7, "\u97f3\u8f68"

    .line 1722
    :goto_168
    invoke-virtual {v2, v7}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    .line 1724
    const-string v7, "\u3011"

    invoke-virtual {v2, v7}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    .line 1725
    invoke-interface {v8}, Ljava/util/List;->isEmpty()Z

    move-result v7

    if-eqz v7, :cond_17b

    const-string v7, "\u65e0"

    invoke-virtual {v2, v7}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    .line 2209
    :cond_17b
    invoke-interface {v8}, Ljava/lang/Iterable;->iterator()Ljava/util/Iterator;

    move-result-object v7

    move v8, v3

    :goto_180
    invoke-interface {v7}, Ljava/util/Iterator;->hasNext()Z

    move-result v9

    if-eqz v9, :cond_1ac

    invoke-interface {v7}, Ljava/util/Iterator;->next()Ljava/lang/Object;

    move-result-object v9

    add-int/lit8 v10, v8, 0x1

    if-gez v8, :cond_191

    invoke-static {}, Lkotlin/collections/CollectionsKt__CollectionsKt;->throwIndexOverflow()V

    :cond_191
    check-cast v9, Lcom/github/tvbox/osc/player/TrackInfoBean;

    if-lez v8, :cond_19a

    .line 1727
    const-string v8, "\uff1b"

    invoke-virtual {v2, v8}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    .line 1728
    :cond_19a
    invoke-static {v9}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSheetsKt;->label(Lcom/github/tvbox/osc/player/TrackInfoBean;)Ljava/lang/String;

    move-result-object v8

    invoke-virtual {v2, v8}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    .line 1729
    iget-boolean v8, v9, Lcom/github/tvbox/osc/player/TrackInfoBean;->selected:Z

    if-eqz v8, :cond_1aa

    const-string v8, "\uff08\u5f53\u524d\u9009\u4e2d\uff09"

    invoke-virtual {v2, v8}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    :cond_1aa
    move v8, v10

    goto :goto_180

    .line 1731
    :cond_1ac
    invoke-virtual {v2, v0}, Ljava/lang/StringBuilder;->append(C)Ljava/lang/StringBuilder;

    goto :goto_137

    .line 1734
    :cond_1b0
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getMedia3Available()Z

    move-result v3

    if-eqz v3, :cond_1c1

    instance-of v3, v1, Lcom/github/tvbox/osc/player/ExoPlayer;

    if-eqz v3, :cond_1c1

    check-cast v1, Lcom/github/tvbox/osc/player/ExoPlayer;

    invoke-virtual {v1}, Lxyz/doikki/videoplayer/exo/ExoMediaPlayer;->getPlaybackDiagnostics()Ljava/util/Map;

    move-result-object p0

    goto :goto_1ee

    .line 1735
    :cond_1c1
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getIjkAvailable()Z

    move-result p0

    if-eqz p0, :cond_1ea

    instance-of p0, v1, Lcom/github/tvbox/osc/player/IjkMediaPlayer;

    if-eqz p0, :cond_1ea

    check-cast v1, Lcom/github/tvbox/osc/player/IjkMediaPlayer;

    invoke-virtual {v1}, Lxyz/doikki/videoplayer/ijk/IjkPlayer;->describeAudioTracks()Ljava/lang/String;

    move-result-object p0

    const-string v3, "\u97f3\u8f68\u4fe1\u606f"

    invoke-static {v3, p0}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object p0

    const-string v3, "\u64ad\u653e\u5185\u6838"

    invoke-virtual {v1}, Lxyz/doikki/videoplayer/ijk/IjkPlayer;->describePlayerMeta()Ljava/lang/String;

    move-result-object v1

    invoke-static {v3, v1}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object v1

    filled-new-array {p0, v1}, [Lkotlin/Pair;

    move-result-object p0

    invoke-static {p0}, Lkotlin/collections/MapsKt__MapsKt;->mapOf([Lkotlin/Pair;)Ljava/util/Map;

    move-result-object p0

    goto :goto_1ee

    :cond_1ea
    invoke-static {}, Lkotlin/collections/MapsKt__MapsKt;->emptyMap()Ljava/util/Map;

    move-result-object p0

    .line 1737
    :goto_1ee
    invoke-virtual {p0}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    invoke-interface {p0}, Ljava/util/Map;->entrySet()Ljava/util/Set;

    move-result-object p0

    invoke-interface {p0}, Ljava/util/Set;->iterator()Ljava/util/Iterator;

    move-result-object p0

    :goto_1f9
    invoke-interface {p0}, Ljava/util/Iterator;->hasNext()Z

    move-result v1

    if-eqz v1, :cond_225

    invoke-interface {p0}, Ljava/util/Iterator;->next()Ljava/lang/Object;

    move-result-object v1

    check-cast v1, Ljava/util/Map$Entry;

    invoke-interface {v1}, Ljava/util/Map$Entry;->getKey()Ljava/lang/Object;

    move-result-object v3

    check-cast v3, Ljava/lang/String;

    invoke-interface {v1}, Ljava/util/Map$Entry;->getValue()Ljava/lang/Object;

    move-result-object v1

    check-cast v1, Ljava/lang/String;

    const/16 v4, 0x3010

    invoke-virtual {v2, v4}, Ljava/lang/StringBuilder;->append(C)Ljava/lang/StringBuilder;

    invoke-virtual {v2, v3}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const/16 v3, 0x3011

    invoke-virtual {v2, v3}, Ljava/lang/StringBuilder;->append(C)Ljava/lang/StringBuilder;

    invoke-virtual {v2, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v2, v0}, Ljava/lang/StringBuilder;->append(C)Ljava/lang/StringBuilder;

    goto :goto_1f9

    .line 1738
    :cond_225
    const-string p0, ""

    invoke-static {p0}, Lxyz/doikki/videoplayer/player/PlaybackEventLog;->dump(Ljava/lang/String;)Ljava/lang/String;

    move-result-object p0

    .line 1739
    invoke-virtual {p0}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    invoke-static {p0}, Lkotlin/text/StringsKt__StringsKt;->isBlank(Ljava/lang/CharSequence;)Z

    move-result v0

    if-nez v0, :cond_23c

    const-string v0, "\u3010\u4e8b\u4ef6\u6d41\u6c34\u3011\n"

    invoke-virtual {v2, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v2, p0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    .line 1740
    :cond_23c
    invoke-virtual {v2}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p0

    return-object p0
.end method

.method public final episodeQuery(Ljava/lang/String;)Ljava/lang/String;
    .registers 2

    .line 1019
    invoke-static {p1}, Lkotlin/text/StringsKt__StringsKt;->trim(Ljava/lang/CharSequence;)Ljava/lang/CharSequence;

    move-result-object p0

    invoke-virtual {p0}, Ljava/lang/Object;->toString()Ljava/lang/String;

    move-result-object p0

    .line 1020
    sget-object p1, Lcom/github/tvbox/osc/mobile/data/EpisodeNumber;->INSTANCE:Lcom/github/tvbox/osc/mobile/data/EpisodeNumber;

    invoke-virtual {p1, p0}, Lcom/github/tvbox/osc/mobile/data/EpisodeNumber;->parse(Ljava/lang/String;)Ljava/lang/Integer;

    move-result-object p1

    if-eqz p1, :cond_1c

    invoke-virtual {p1}, Ljava/lang/Integer;->intValue()I

    move-result p1

    invoke-static {p1}, Ljava/lang/String;->valueOf(I)Ljava/lang/String;

    move-result-object p1

    if-nez p1, :cond_1b

    goto :goto_1c

    :cond_1b
    return-object p1

    :cond_1c
    :goto_1c
    return-object p0
.end method

.method public final finishPrime()V
    .registers 5

    .line 649
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lcom/github/tvbox/osc/player/MyVideoView;->pause()V

    .line 650
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lxyz/doikki/videoplayer/player/VideoView;->isPlaying()Z

    move-result v0

    if-eqz v0, :cond_e

    return-void

    :cond_e
    const/4 v0, 0x0

    .line 651
    iput-boolean v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->pauseOnPrepared:Z

    .line 652
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lcom/github/tvbox/osc/player/MyVideoView;->getCurrentPosition()J

    move-result-wide v0

    const-wide/16 v2, 0x1

    invoke-static {v0, v1, v2, v3}, Lkotlin/ranges/RangesKt___RangesKt;->coerceAtLeast(JJ)J

    move-result-wide v0

    invoke-virtual {p0, v0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->seekPlayerTo(J)V

    return-void
.end method

.method public final formatDanmakuOffset(J)Ljava/lang/String;
    .registers 10

    const-wide/16 v0, 0x0

    cmp-long p0, p1, v0

    if-nez p0, :cond_9

    .line 1139
    const-string p0, "\u65e0"

    return-object p0

    :cond_9
    if-lez p0, :cond_d

    const/4 p0, 0x1

    goto :goto_e

    :cond_d
    const/4 p0, 0x0

    .line 1141
    :goto_e
    invoke-static {p1, p2}, Ljava/lang/Math;->abs(J)J

    move-result-wide p1

    const-wide/16 v2, 0x3e8

    div-long/2addr p1, v2

    const-wide/16 v2, 0x3c

    .line 1142
    div-long v4, p1, v2

    .line 1143
    rem-long/2addr p1, v2

    .line 1144
    new-instance v2, Ljava/lang/StringBuilder;

    invoke-direct {v2}, Ljava/lang/StringBuilder;-><init>()V

    cmp-long v3, v4, v0

    if-lez v3, :cond_37

    .line 1145
    new-instance v6, Ljava/lang/StringBuilder;

    invoke-direct {v6}, Ljava/lang/StringBuilder;-><init>()V

    invoke-virtual {v6, v4, v5}, Ljava/lang/StringBuilder;->append(J)Ljava/lang/StringBuilder;

    const-string v4, "\u5206"

    invoke-virtual {v6, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v6}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v4

    invoke-virtual {v2, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    :cond_37
    cmp-long v0, p1, v0

    if-gtz v0, :cond_3d

    if-nez v3, :cond_51

    .line 1146
    :cond_3d
    new-instance v0, Ljava/lang/StringBuilder;

    invoke-direct {v0}, Ljava/lang/StringBuilder;-><init>()V

    invoke-virtual {v0, p1, p2}, Ljava/lang/StringBuilder;->append(J)Ljava/lang/StringBuilder;

    const-string p1, "\u79d2"

    invoke-virtual {v0, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p1

    invoke-virtual {v2, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    .line 1144
    :cond_51
    invoke-virtual {v2}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p1

    if-eqz p0, :cond_5e

    .line 1148
    const-string p0, "\u63d0\u524d "

    :goto_59
    invoke-virtual {p0, p1}, Ljava/lang/String;->concat(Ljava/lang/String;)Ljava/lang/String;

    move-result-object p0

    return-object p0

    :cond_5e
    const-string p0, "\u5ef6\u540e "

    goto :goto_59
.end method

.method public final getAudioDecode()I
    .registers 1

    .line 180
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->audioDecode$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 78
    invoke-interface {p0}, Landroidx/compose/runtime/IntState;->getIntValue()I

    move-result p0

    return p0
.end method

.method public final getAudioOnly()Z
    .registers 1

    .line 226
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->audioOnly$delegate:Landroidx/compose/runtime/MutableState;

    .line 85
    invoke-interface {p0}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/lang/Boolean;

    invoke-virtual {p0}, Ljava/lang/Boolean;->booleanValue()Z

    move-result p0

    return p0
.end method

.method public final getBackgroundPlayback()Ljava/lang/Boolean;
    .registers 1

    .line 237
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->backgroundPlayback$delegate:Landroidx/compose/runtime/MutableState;

    .line 85
    invoke-interface {p0}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/lang/Boolean;

    return-object p0
.end method

.method public final getBoostActive()Z
    .registers 1

    .line 249
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->boostActive$delegate:Landroidx/compose/runtime/MutableState;

    .line 85
    invoke-interface {p0}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/lang/Boolean;

    invoke-virtual {p0}, Ljava/lang/Boolean;->booleanValue()Z

    move-result p0

    return p0
.end method

.method public final getBottomProgress()I
    .registers 1

    .line 262
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->bottomProgress$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 78
    invoke-interface {p0}, Landroidx/compose/runtime/IntState;->getIntValue()I

    move-result p0

    return p0
.end method

.method public final getBuffered()I
    .registers 1

    .line 135
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->buffered$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 78
    invoke-interface {p0}, Landroidx/compose/runtime/IntState;->getIntValue()I

    move-result p0

    return p0
.end method

.method public final getCanMirror()Z
    .registers 1

    .line 1458
    iget p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->activeRender:I

    if-nez p0, :cond_6

    const/4 p0, 0x1

    return p0

    :cond_6
    const/4 p0, 0x0

    return p0
.end method

.method public final getCanReparse()Z
    .registers 1

    .line 149
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->canReparse$delegate:Landroidx/compose/runtime/MutableState;

    .line 85
    invoke-interface {p0}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/lang/Boolean;

    invoke-virtual {p0}, Ljava/lang/Boolean;->booleanValue()Z

    move-result p0

    return p0
.end method

.method public final getCurrentLyric()Ljava/lang/String;
    .registers 1

    .line 233
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->currentLyric$delegate:Landroidx/compose/runtime/MutableState;

    .line 85
    invoke-interface {p0}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/lang/String;

    return-object p0
.end method

.method public final getDanmakuOffsetMs()J
    .registers 3

    .line 1111
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmakuOffsetMs$delegate:Landroidx/compose/runtime/MutableLongState;

    .line 79
    invoke-interface {p0}, Landroidx/compose/runtime/LongState;->getLongValue()J

    move-result-wide v0

    return-wide v0
.end method

.method public final getDanmakuOn()Z
    .registers 1

    .line 172
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmakuOn$delegate:Landroidx/compose/runtime/MutableState;

    .line 85
    invoke-interface {p0}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/lang/Boolean;

    invoke-virtual {p0}, Ljava/lang/Boolean;->booleanValue()Z

    move-result p0

    return p0
.end method

.method public final getDiscChapters()Ljava/util/List;
    .registers 1

    .line 184
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->discChapters$delegate:Landroidx/compose/runtime/MutableState;

    .line 85
    invoke-interface {p0}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/util/List;

    return-object p0
.end method

.method public final getDiscEditions()Ljava/util/List;
    .registers 1

    .line 186
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->discEditions$delegate:Landroidx/compose/runtime/MutableState;

    .line 85
    invoke-interface {p0}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/util/List;

    return-object p0
.end method

.method public final getDolbyVisionOutput()I
    .registers 1

    .line 182
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->dolbyVisionOutput$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 78
    invoke-interface {p0}, Landroidx/compose/runtime/IntState;->getIntValue()I

    move-result p0

    return p0
.end method

.method public final getDuration()J
    .registers 3

    .line 133
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->duration$delegate:Landroidx/compose/runtime/MutableLongState;

    .line 79
    invoke-interface {p0}, Landroidx/compose/runtime/LongState;->getLongValue()J

    move-result-wide v0

    return-wide v0
.end method

.method public final getEngine()I
    .registers 1

    .line 143
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->engine$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 78
    invoke-interface {p0}, Landroidx/compose/runtime/IntState;->getIntValue()I

    move-result p0

    return p0
.end method

.method public final getFlipY()Z
    .registers 1

    .line 223
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->flipY$delegate:Landroidx/compose/runtime/MutableState;

    .line 85
    invoke-interface {p0}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/lang/Boolean;

    invoke-virtual {p0}, Ljava/lang/Boolean;->booleanValue()Z

    move-result p0

    return p0
.end method

.method public final getHasDanmaku()Z
    .registers 1

    .line 170
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->hasDanmaku$delegate:Landroidx/compose/runtime/MutableState;

    .line 85
    invoke-interface {p0}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/lang/Boolean;

    invoke-virtual {p0}, Ljava/lang/Boolean;->booleanValue()Z

    move-result p0

    return p0
.end method

.method public final getHost()Landroid/widget/FrameLayout;
    .registers 1

    .line 89
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->host:Landroid/widget/FrameLayout;

    return-object p0
.end method

.method public final getIjkAvailable()Z
    .registers 1

    .line 82
    const-string p0, "ijk"

    invoke-static {p0}, Lcom/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap;->hasCapability(Ljava/lang/String;)Z

    move-result p0

    return p0
.end method

.method public final getLongPressSpeed()F
    .registers 1

    .line 247
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->longPressSpeed$delegate:Landroidx/compose/runtime/MutableFloatState;

    .line 80
    invoke-interface {p0}, Landroidx/compose/runtime/FloatState;->getFloatValue()F

    move-result p0

    return p0
.end method

.method public final getMedia3Available()Z
    .registers 1

    .line 81
    const-string p0, "media3"

    invoke-static {p0}, Lcom/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap;->hasCapability(Ljava/lang/String;)Z

    move-result p0

    return p0
.end method

.method public final getMediaPoster()Ljava/lang/String;
    .registers 1

    .line 229
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->mediaPoster$delegate:Landroidx/compose/runtime/MutableState;

    .line 85
    invoke-interface {p0}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/lang/String;

    return-object p0
.end method

.method public final getMessage()Ljava/lang/String;
    .registers 1

    .line 154
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->message$delegate:Landroidx/compose/runtime/MutableState;

    .line 85
    invoke-interface {p0}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/lang/String;

    return-object p0
.end method

.method public final getMirrored()Z
    .registers 1

    .line 221
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->mirrored$delegate:Landroidx/compose/runtime/MutableState;

    .line 85
    invoke-interface {p0}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/lang/Boolean;

    invoke-virtual {p0}, Ljava/lang/Boolean;->booleanValue()Z

    move-result p0

    return p0
.end method

.method public final getMuted()Z
    .registers 1

    .line 212
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->muted$delegate:Landroidx/compose/runtime/MutableState;

    .line 85
    invoke-interface {p0}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/lang/Boolean;

    invoke-virtual {p0}, Ljava/lang/Boolean;->booleanValue()Z

    move-result p0

    return p0
.end method

.method public final getNextLyric()Ljava/lang/String;
    .registers 1

    .line 235
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->nextLyric$delegate:Landroidx/compose/runtime/MutableState;

    .line 85
    invoke-interface {p0}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/lang/String;

    return-object p0
.end method

.method public final getOnCompleted()Lkotlin/jvm/functions/Function0;
    .registers 1

    .line 269
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->onCompleted:Lkotlin/jvm/functions/Function0;

    return-object p0
.end method

.method public final getOnHistoryProgress()Lkotlin/jvm/functions/Function3;
    .registers 1

    .line 297
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->onHistoryProgress:Lkotlin/jvm/functions/Function3;

    return-object p0
.end method

.method public final getOsdFontSize()I
    .registers 1

    .line 259
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->osdFontSize$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 78
    invoke-interface {p0}, Landroidx/compose/runtime/IntState;->getIntValue()I

    move-result p0

    return p0
.end method

.method public final getOsdProgress()Ljava/lang/Boolean;
    .registers 1

    .line 255
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->osdProgress$delegate:Landroidx/compose/runtime/MutableState;

    .line 85
    invoke-interface {p0}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/lang/Boolean;

    return-object p0
.end method

.method public final getOsdSpeed()Ljava/lang/Boolean;
    .registers 1

    .line 253
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->osdSpeed$delegate:Landroidx/compose/runtime/MutableState;

    .line 85
    invoke-interface {p0}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/lang/Boolean;

    return-object p0
.end method

.method public final getOsdTime()Ljava/lang/Boolean;
    .registers 1

    .line 251
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->osdTime$delegate:Landroidx/compose/runtime/MutableState;

    .line 85
    invoke-interface {p0}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/lang/Boolean;

    return-object p0
.end method

.method public final getOsdTitle()Ljava/lang/Boolean;
    .registers 1

    .line 257
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->osdTitle$delegate:Landroidx/compose/runtime/MutableState;

    .line 85
    invoke-interface {p0}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/lang/Boolean;

    return-object p0
.end method

.method public final getParseFrom()Ljava/lang/String;
    .registers 1

    .line 146
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->parseFrom$delegate:Landroidx/compose/runtime/MutableState;

    .line 85
    invoke-interface {p0}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/lang/String;

    return-object p0
.end method

.method public final getPlayState()I
    .registers 1

    .line 137
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->playState$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 78
    invoke-interface {p0}, Landroidx/compose/runtime/IntState;->getIntValue()I

    move-result p0

    return p0
.end method

.method public final getPlayToken()I
    .registers 1

    .line 452
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->playToken$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 78
    invoke-interface {p0}, Landroidx/compose/runtime/IntState;->getIntValue()I

    move-result p0

    return p0
.end method

.method public final getPlaying()Z
    .registers 1

    .line 129
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->playing$delegate:Landroidx/compose/runtime/MutableState;

    .line 85
    invoke-interface {p0}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/lang/Boolean;

    invoke-virtual {p0}, Ljava/lang/Boolean;->booleanValue()Z

    move-result p0

    return p0
.end method

.method public final getPosition()J
    .registers 3

    .line 131
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->position$delegate:Landroidx/compose/runtime/MutableLongState;

    .line 79
    invoke-interface {p0}, Landroidx/compose/runtime/LongState;->getLongValue()J

    move-result-wide v0

    return-wide v0
.end method

.method public final getReparseBusy()Z
    .registers 1

    .line 152
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->reparseBusy$delegate:Landroidx/compose/runtime/MutableState;

    .line 85
    invoke-interface {p0}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/lang/Boolean;

    invoke-virtual {p0}, Ljava/lang/Boolean;->booleanValue()Z

    move-result p0

    return p0
.end method

.method public final getRepeat()Lcom/github/tvbox/osc/mobile/ui/player/RepeatMode;
    .registers 1

    .line 245
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->repeat$delegate:Landroidx/compose/runtime/MutableState;

    .line 85
    invoke-interface {p0}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Lcom/github/tvbox/osc/mobile/ui/player/RepeatMode;

    return-object p0
.end method

.method public final getScale()I
    .registers 1

    .line 141
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->scale$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 78
    invoke-interface {p0}, Landroidx/compose/runtime/IntState;->getIntValue()I

    move-result p0

    return p0
.end method

.method public final getSeekStepMs()J
    .registers 5

    .line 445
    sget-object p0, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->INSTANCE:Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->getSeekStep()I

    move-result p0

    int-to-long v0, p0

    const-wide/16 v2, 0x3e8

    mul-long/2addr v0, v2

    return-wide v0
.end method

.method public final getSkipIntro()I
    .registers 1

    .line 241
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->skipIntro$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 78
    invoke-interface {p0}, Landroidx/compose/runtime/IntState;->getIntValue()I

    move-result p0

    return p0
.end method

.method public final getSkipOutro()I
    .registers 1

    .line 243
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->skipOutro$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 78
    invoke-interface {p0}, Landroidx/compose/runtime/IntState;->getIntValue()I

    move-result p0

    return p0
.end method

.method public final getSleepMinutes()I
    .registers 1

    .line 239
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->sleepMinutes$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 78
    invoke-interface {p0}, Landroidx/compose/runtime/IntState;->getIntValue()I

    move-result p0

    return p0
.end method

.method public final getSpeed()F
    .registers 1

    .line 139
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->speed$delegate:Landroidx/compose/runtime/MutableFloatState;

    .line 80
    invoke-interface {p0}, Landroidx/compose/runtime/FloatState;->getFloatValue()F

    move-result p0

    return p0
.end method

.method public final getSubtitleColor()I
    .registers 1

    .line 196
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleColor$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 78
    invoke-interface {p0}, Landroidx/compose/runtime/IntState;->getIntValue()I

    move-result p0

    return p0
.end method

.method public final getSubtitleDelay()J
    .registers 3

    .line 176
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleDelay$delegate:Landroidx/compose/runtime/MutableLongState;

    .line 79
    invoke-interface {p0}, Landroidx/compose/runtime/LongState;->getLongValue()J

    move-result-wide v0

    return-wide v0
.end method

.method public final getSubtitleOffsetPercent()I
    .registers 1

    .line 190
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleOffsetPercent$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 78
    invoke-interface {p0}, Landroidx/compose/runtime/IntState;->getIntValue()I

    move-result p0

    return p0
.end method

.method public final getSubtitleOn()Z
    .registers 1

    .line 174
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleOn$delegate:Landroidx/compose/runtime/MutableState;

    .line 85
    invoke-interface {p0}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/lang/Boolean;

    invoke-virtual {p0}, Ljava/lang/Boolean;->booleanValue()Z

    move-result p0

    return p0
.end method

.method public final getSubtitlePosition()I
    .registers 1

    .line 188
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitlePosition$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 78
    invoke-interface {p0}, Landroidx/compose/runtime/IntState;->getIntValue()I

    move-result p0

    return p0
.end method

.method public final getSubtitleSize()I
    .registers 1

    .line 194
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleSize$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 78
    invoke-interface {p0}, Landroidx/compose/runtime/IntState;->getIntValue()I

    move-result p0

    return p0
.end method

.method public final getSubtitleStroke()Ljava/lang/Boolean;
    .registers 1

    .line 198
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleStroke$delegate:Landroidx/compose/runtime/MutableState;

    .line 85
    invoke-interface {p0}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/lang/Boolean;

    return-object p0
.end method

.method public final getTcpSpeed()J
    .registers 3

    .line 219
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->tcpSpeed$delegate:Landroidx/compose/runtime/MutableLongState;

    .line 79
    invoke-interface {p0}, Landroidx/compose/runtime/LongState;->getLongValue()J

    move-result-wide v0

    return-wide v0
.end method

.method public final getTitle()Ljava/lang/String;
    .registers 1

    .line 127
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->title$delegate:Landroidx/compose/runtime/MutableState;

    .line 85
    invoke-interface {p0}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/lang/String;

    return-object p0
.end method

.method public final getVideoAspect()F
    .registers 1

    .line 214
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoAspect$delegate:Landroidx/compose/runtime/MutableFloatState;

    .line 80
    invoke-interface {p0}, Landroidx/compose/runtime/FloatState;->getFloatValue()F

    move-result p0

    return p0
.end method

.method public final getVideoDecode()I
    .registers 1

    .line 178
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoDecode$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 78
    invoke-interface {p0}, Landroidx/compose/runtime/IntState;->getIntValue()I

    move-result p0

    return p0
.end method

.method public final getVideoSizeText()Ljava/lang/String;
    .registers 1

    .line 216
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoSizeText$delegate:Landroidx/compose/runtime/MutableState;

    .line 85
    invoke-interface {p0}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/lang/String;

    return-object p0
.end method

.method public final getVideoView()Lcom/github/tvbox/osc/player/MyVideoView;
    .registers 1

    .line 91
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    return-object p0
.end method

.method public final hintMeteredNetwork(Ljava/lang/String;)V
    .registers 6

    .line 630
    iget-boolean v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->meteredHinted:Z

    if-nez v0, :cond_59

    sget-object v0, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->INSTANCE:Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;

    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->getCellularHint()Z

    move-result v0

    if-nez v0, :cond_d

    goto :goto_59

    .line 631
    :cond_d
    sget-object v0, Ljava/util/Locale;->ROOT:Ljava/util/Locale;

    invoke-virtual {p1, v0}, Ljava/lang/String;->toLowerCase(Ljava/util/Locale;)Ljava/lang/String;

    move-result-object p1

    invoke-virtual {p1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    .line 632
    const-string v0, "http"

    const/4 v1, 0x0

    const/4 v2, 0x2

    const/4 v3, 0x0

    invoke-static {p1, v0, v1, v2, v3}, Lkotlin/text/StringsKt__StringsJVMKt;->startsWith$default(Ljava/lang/String;Ljava/lang/String;ZILjava/lang/Object;)Z

    move-result v0

    if-eqz v0, :cond_59

    const-string v0, "://127.0.0.1"

    invoke-static {p1, v0, v1, v2, v3}, Lkotlin/text/StringsKt__StringsKt;->contains$default(Ljava/lang/CharSequence;Ljava/lang/CharSequence;ZILjava/lang/Object;)Z

    move-result v0

    if-nez v0, :cond_59

    const-string v0, "://localhost"

    invoke-static {p1, v0, v1, v2, v3}, Lkotlin/text/StringsKt__StringsKt;->contains$default(Ljava/lang/CharSequence;Ljava/lang/CharSequence;ZILjava/lang/Object;)Z

    move-result p1

    if-eqz p1, :cond_32

    goto :goto_59

    .line 633
    :cond_32
    iget-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->appContext:Landroid/content/Context;

    const-string v0, "connectivity"

    invoke-virtual {p1, v0}, Landroid/content/Context;->getSystemService(Ljava/lang/String;)Ljava/lang/Object;

    move-result-object p1

    instance-of v0, p1, Landroid/net/ConnectivityManager;

    if-eqz v0, :cond_41

    move-object v3, p1

    check-cast v3, Landroid/net/ConnectivityManager;

    :cond_41
    if-nez v3, :cond_44

    goto :goto_59

    .line 634
    :cond_44
    invoke-virtual {v3}, Landroid/net/ConnectivityManager;->isActiveNetworkMetered()Z

    move-result p1

    if-nez p1, :cond_4b

    goto :goto_59

    :cond_4b
    const/4 p1, 0x1

    .line 635
    iput-boolean p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->meteredHinted:Z

    .line 636
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->appContext:Landroid/content/Context;

    const-string p1, "\u6b63\u5728\u4f7f\u7528\u79fb\u52a8\u6570\u636e\u64ad\u653e\uff0c\u6ce8\u610f\u6d41\u91cf\u6d88\u8017"

    invoke-static {p0, p1, v1}, Landroid/widget/Toast;->makeText(Landroid/content/Context;Ljava/lang/CharSequence;I)Landroid/widget/Toast;

    move-result-object p0

    invoke-virtual {p0}, Landroid/widget/Toast;->show()V

    :cond_59
    :goto_59
    return-void
.end method

.method public final installedExo(Lxyz/doikki/videoplayer/player/AbstractPlayer;)Lcom/github/tvbox/osc/player/ExoPlayer;
    .registers 3

    .line 84
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getMedia3Available()Z

    move-result p0

    const/4 v0, 0x0

    if-eqz p0, :cond_e

    instance-of p0, p1, Lcom/github/tvbox/osc/player/ExoPlayer;

    if-eqz p0, :cond_e

    check-cast p1, Lcom/github/tvbox/osc/player/ExoPlayer;

    return-object p1

    :cond_e
    return-object v0
.end method

.method public final isAudioUrl(Ljava/lang/String;)Z
    .registers 11

    const/16 p0, 0x3f

    const/4 v0, 0x0

    const/4 v1, 0x2

    .line 1478
    invoke-static {p1, p0, v0, v1, v0}, Lkotlin/text/StringsKt__StringsKt;->substringBefore$default(Ljava/lang/String;CLjava/lang/String;ILjava/lang/Object;)Ljava/lang/String;

    move-result-object p0

    const/16 p1, 0x23

    invoke-static {p0, p1, v0, v1, v0}, Lkotlin/text/StringsKt__StringsKt;->substringBefore$default(Ljava/lang/String;CLjava/lang/String;ILjava/lang/Object;)Ljava/lang/String;

    move-result-object p0

    sget-object p1, Ljava/util/Locale;->ROOT:Ljava/util/Locale;

    invoke-virtual {p0, p1}, Ljava/lang/String;->toLowerCase(Ljava/util/Locale;)Ljava/lang/String;

    move-result-object p0

    invoke-virtual {p0}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    .line 1479
    const-string v7, ".ogg"

    const-string v8, ".opus"

    const-string v2, ".mp3"

    const-string v3, ".flac"

    const-string v4, ".m4a"

    const-string v5, ".aac"

    const-string v6, ".wav"

    filled-new-array/range {v2 .. v8}, [Ljava/lang/String;

    move-result-object p1

    invoke-static {p1}, Lkotlin/collections/CollectionsKt__CollectionsKt;->listOf([Ljava/lang/Object;)Ljava/util/List;

    move-result-object p1

    const/4 v2, 0x0

    if-eqz p1, :cond_37

    .line 2091
    invoke-interface {p1}, Ljava/util/Collection;->isEmpty()Z

    move-result v3

    if-eqz v3, :cond_37

    goto :goto_4e

    .line 2092
    :cond_37
    invoke-interface {p1}, Ljava/lang/Iterable;->iterator()Ljava/util/Iterator;

    move-result-object p1

    :cond_3b
    invoke-interface {p1}, Ljava/util/Iterator;->hasNext()Z

    move-result v3

    if-eqz v3, :cond_4e

    invoke-interface {p1}, Ljava/util/Iterator;->next()Ljava/lang/Object;

    move-result-object v3

    check-cast v3, Ljava/lang/String;

    .line 1480
    invoke-static {p0, v3, v2, v1, v0}, Lkotlin/text/StringsKt__StringsJVMKt;->endsWith$default(Ljava/lang/String;Ljava/lang/String;ZILjava/lang/Object;)Z

    move-result v3

    if-eqz v3, :cond_3b

    goto :goto_56

    :cond_4e
    :goto_4e
    const-string p1, "mp3://"

    invoke-static {p0, p1, v2, v1, v0}, Lkotlin/text/StringsKt__StringsJVMKt;->startsWith$default(Ljava/lang/String;Ljava/lang/String;ZILjava/lang/Object;)Z

    move-result p0

    if-eqz p0, :cond_58

    :goto_56
    const/4 p0, 0x1

    return p0

    :cond_58
    return v2
.end method

.method public final isPgsSubtitle(Ljava/lang/String;)Z
    .registers 4

    .line 1322
    invoke-static {p1}, Landroid/net/Uri;->parse(Ljava/lang/String;)Landroid/net/Uri;

    move-result-object p0

    invoke-virtual {p0}, Landroid/net/Uri;->getPath()Ljava/lang/String;

    move-result-object p0

    const/4 p1, 0x0

    if-eqz p0, :cond_15

    const-string v0, ".sup"

    const/4 v1, 0x1

    invoke-static {p0, v0, v1}, Lkotlin/text/StringsKt__StringsJVMKt;->endsWith(Ljava/lang/String;Ljava/lang/String;Z)Z

    move-result p0

    if-ne p0, v1, :cond_15

    return v1

    :cond_15
    return p1
.end method

.method public final layoutExternalSubtitle()V
    .registers 6

    .line 851
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->host:Landroid/widget/FrameLayout;

    invoke-virtual {v0}, Landroid/view/View;->getHeight()I

    move-result v0

    invoke-static {v0}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v0

    invoke-virtual {v0}, Ljava/lang/Number;->intValue()I

    move-result v1

    if-lez v1, :cond_11

    goto :goto_12

    :cond_11
    const/4 v0, 0x0

    :goto_12
    const/4 v1, 0x0

    const/16 v2, 0x30

    if-eqz v0, :cond_38

    invoke-virtual {v0}, Ljava/lang/Integer;->intValue()I

    move-result v0

    int-to-float v0, v0

    .line 852
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSubtitleOffsetPercent()I

    move-result v3

    int-to-float v3, v3

    const/high16 v4, 0x42c80000    # 100.0f

    div-float/2addr v3, v4

    const v4, 0x3d75c28f    # 0.06f

    add-float/2addr v3, v4

    mul-float/2addr v0, v3

    float-to-int v0, v0

    .line 853
    iget-object v3, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleView:Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;

    invoke-virtual {v3}, Landroid/view/View;->getPaddingBottom()I

    move-result v3

    if-eq v3, v0, :cond_37

    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleView:Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;

    invoke-virtual {p0, v2, v1, v2, v0}, Landroid/view/View;->setPadding(IIII)V

    :cond_37
    return-void

    .line 851
    :cond_38
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleView:Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;

    const/16 v0, 0x48

    invoke-virtual {p0, v2, v1, v2, v0}, Landroid/view/View;->setPadding(IIII)V

    return-void
.end method

.method public final loadDanmaku(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function1;)V
    .registers 9

    .line 601
    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->applyDanmakuOffset(Ljava/lang/String;)Ljava/lang/String;

    move-result-object p1

    .line 602
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmuController:Lcom/github/tvbox/osc/player/danmu/DanmuController;

    if-nez v0, :cond_e

    if-eqz p4, :cond_d

    .line 604
    invoke-interface {p4}, Lkotlin/jvm/functions/Function0;->invoke()Ljava/lang/Object;

    :cond_d
    return-void

    .line 607
    :cond_e
    invoke-static {p1}, Lcom/github/tvbox/osc/player/danmu/DanmuLoadController;->isWsDanmakuUrl(Ljava/lang/String;)Z

    move-result v1

    const/4 v2, 0x0

    if-eqz v1, :cond_1c

    .line 609
    invoke-interface {v0, p1, p2, p3, v2}, Lcom/github/tvbox/osc/player/danmu/DanmuController;->check(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Lcom/github/tvbox/osc/player/danmu/DanmuLoadController$LoadCallback;)V

    .line 610
    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->connectWsDanmaku(Ljava/lang/String;)V

    return-void

    .line 613
    :cond_1c
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->wsDanmaku:Lcom/github/tvbox/osc/mobile/ui/player/WsDanmakuService;

    if-eqz p0, :cond_23

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/WsDanmakuService;->close()V

    :cond_23
    if-nez p4, :cond_27

    if-eqz p5, :cond_2c

    .line 615
    :cond_27
    new-instance v2, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$loadDanmaku$callback$1;

    invoke-direct {v2, p4, p5}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$loadDanmaku$callback$1;-><init>(Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function1;)V

    .line 625
    :cond_2c
    invoke-interface {v0, p1, p2, p3, v2}, Lcom/github/tvbox/osc/player/danmu/DanmuController;->check(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Lcom/github/tvbox/osc/player/danmu/DanmuLoadController$LoadCallback;)V

    return-void
.end method

.method public final loadDanmakuXml(Ljava/lang/String;)V
    .registers 13

    invoke-virtual {p1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    .line 1071
    invoke-static {p1}, Lkotlin/text/StringsKt__StringsKt;->isBlank(Ljava/lang/CharSequence;)Z

    move-result v0

    if-eqz v0, :cond_f

    .line 1072
    const-string p1, "\u672a\u627e\u5230\u6709\u6548\u5f39\u5e55"

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setMessage(Ljava/lang/String;)V

    return-void

    .line 1075
    :cond_f
    invoke-static {}, Lcom/github/tvbox/osc/util/DanmuHelper;->isOpen()Z

    move-result v0

    .line 1076
    iget-object v1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    if-eqz v1, :cond_1a

    invoke-virtual {v1, p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->setDanmaku(Ljava/lang/String;)V

    :cond_1a
    const/4 v1, 0x1

    .line 1077
    invoke-virtual {p0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setDanmakuOn(Z)V

    .line 1078
    invoke-static {v1}, Lcom/github/tvbox/osc/util/DanmuHelper;->setOpen(Z)V

    if-nez v0, :cond_2f

    .line 1079
    sget-object v0, Lcom/github/tvbox/osc/mobile/ui/player/DanmakuToast;->INSTANCE:Lcom/github/tvbox/osc/mobile/ui/player/DanmakuToast;

    iget-object v1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->appContext:Landroid/content/Context;

    invoke-virtual {v1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    const-string v2, "\u5df2\u81ea\u52a8\u5f00\u542f\u5f39\u5e55"

    invoke-virtual {v0, v1, v2}, Lcom/github/tvbox/osc/mobile/ui/player/DanmakuToast;->show(Landroid/content/Context;Ljava/lang/String;)V

    .line 1082
    :cond_2f
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getTitle()Ljava/lang/String;

    move-result-object v5

    .line 1080
    new-instance v8, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$033878a5023f781c931fad805ff3c37e;

    invoke-direct {v8, p0}, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$033878a5023f781c931fad805ff3c37e;-><init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V

    const/16 v9, 0x8

    const/4 v10, 0x0

    const-string v6, ""

    const/4 v7, 0x0

    move-object v3, p0

    move-object v4, p1

    invoke-static/range {v3 .. v10}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->loadDanmaku$default(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function1;ILjava/lang/Object;)V

    return-void
.end method

.method public final onBackground()V
    .registers 4

    const/4 v0, 0x0

    const/4 v1, 0x0

    const/4 v2, 0x1

    .line 706
    invoke-static {p0, v1, v2, v2, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->updateWatchTime$default(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;ZZILjava/lang/Object;)V

    .line 707
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getBackgroundPlayback()Ljava/lang/Boolean;

    move-result-object v0

    invoke-virtual {v0}, Ljava/lang/Boolean;->booleanValue()Z

    move-result v0

    if-nez v0, :cond_1e

    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lxyz/doikki/videoplayer/player/VideoView;->isPlaying()Z

    move-result v0

    if-nez v0, :cond_19

    goto :goto_1e

    .line 708
    :cond_19
    iput-boolean v2, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->pausedByBackground:Z

    .line 709
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->pause()V

    :cond_1e
    :goto_1e
    return-void
.end method

.method public final onForeground()V
    .registers 2

    .line 713
    iget-boolean v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->pausedByBackground:Z

    if-nez v0, :cond_5

    return-void

    :cond_5
    const/4 v0, 0x0

    .line 714
    iput-boolean v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->pausedByBackground:Z

    .line 715
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->play()V

    return-void
.end method

.method public final onLiveResolutionState(ZLcom/github/tvbox/osc/mobile/data/PlayRequest;)V
    .registers 5

    .line 1546
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->pendingLiveRefresh:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    if-nez v0, :cond_5

    goto :goto_29

    :cond_5
    if-nez p1, :cond_29

    if-eqz p2, :cond_29

    .line 1547
    invoke-virtual {p2}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getRequestId()I

    move-result p1

    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getRequestId()I

    move-result v1

    if-ne p1, v1, :cond_29

    invoke-virtual {p2}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getUrl()Ljava/lang/String;

    move-result-object p1

    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getUrl()Ljava/lang/String;

    move-result-object p2

    invoke-static {p1, p2}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z

    move-result p1

    if-eqz p1, :cond_29

    const/4 p1, 0x0

    .line 1548
    iput-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->pendingLiveRefresh:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    .line 1549
    const-string p1, "\u64ad\u653e\u51fa\u9519\uff0c\u6362\u6761\u7ebf\u8def\u6216\u6362\u64ad\u653e\u5185\u6838\u8bd5\u8bd5"

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setMessage(Ljava/lang/String;)V

    :cond_29
    :goto_29
    return-void
.end method

.method public final onPipModeChanged(Z)V
    .registers 3

    if-eqz p1, :cond_c

    .line 641
    sget-object p1, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->INSTANCE:Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;

    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->getPipHideDanmaku()Z

    move-result p1

    if-eqz p1, :cond_c

    const/4 p1, 0x1

    goto :goto_d

    :cond_c
    const/4 p1, 0x0

    .line 643
    :goto_d
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmakuView:Landroid/view/View;

    instance-of v0, p0, Lcom/github/tvbox/osc/player/danmu/FrameDanmakuView;

    if-eqz v0, :cond_17

    move-object v0, p0

    check-cast v0, Lcom/github/tvbox/osc/player/danmu/FrameDanmakuView;

    goto :goto_18

    :cond_17
    const/4 v0, 0x0

    :goto_18
    if-eqz v0, :cond_1e

    .line 644
    invoke-virtual {v0, p1}, Lcom/github/tvbox/osc/player/danmu/FrameDanmakuView;->setSuppressed(Z)V

    return-void

    :cond_1e
    if-eqz p1, :cond_22

    const/4 p1, 0x0

    goto :goto_24

    :cond_22
    const/high16 p1, 0x3f800000    # 1.0f

    :goto_24
    invoke-virtual {p0, p1}, Landroid/view/View;->setAlpha(F)V

    return-void
.end method

.method public final onRefreshEvent(Lcom/github/tvbox/osc/event/RefreshEvent;)V
    .registers 12
    .annotation runtime Lorg/greenrobot/eventbus/Subscribe;
        threadMode = .enum Lorg/greenrobot/eventbus/ThreadMode;->MAIN:Lorg/greenrobot/eventbus/ThreadMode;
    .end annotation

    invoke-virtual {p1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    .line 280
    iget v0, p1, Lcom/github/tvbox/osc/event/RefreshEvent;->type:I

    const/16 v1, 0x13

    if-eq v0, v1, :cond_a

    goto :goto_24

    .line 281
    :cond_a
    iget-object p1, p1, Lcom/github/tvbox/osc/event/RefreshEvent;->obj:Ljava/lang/Object;

    instance-of v0, p1, Ljava/lang/String;

    const/4 v1, 0x0

    if-eqz v0, :cond_15

    check-cast p1, Ljava/lang/String;

    move-object v3, p1

    goto :goto_16

    :cond_15
    move-object v3, v1

    :goto_16
    if-nez v3, :cond_19

    goto :goto_24

    .line 282
    :cond_19
    iget-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    if-nez p1, :cond_1e

    goto :goto_24

    .line 283
    :cond_1e
    invoke-static {v3}, Lkotlin/text/StringsKt__StringsKt;->isBlank(Ljava/lang/CharSequence;)Z

    move-result v0

    if-eqz v0, :cond_25

    :goto_24
    return-void

    .line 286
    :cond_25
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getTitle()Ljava/lang/String;

    move-result-object v0

    const/4 v2, 0x2

    const-string v4, " \u00b7 "

    invoke-static {v0, v4, v1, v2, v1}, Lkotlin/text/StringsKt__StringsKt;->substringBefore$default(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;ILjava/lang/Object;)Ljava/lang/String;

    move-result-object v0

    invoke-static {v0}, Lkotlin/text/StringsKt__StringsKt;->trim(Ljava/lang/CharSequence;)Ljava/lang/CharSequence;

    move-result-object v0

    invoke-virtual {v0}, Ljava/lang/Object;->toString()Ljava/lang/String;

    move-result-object v0

    .line 287
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getTitle()Ljava/lang/String;

    move-result-object p1

    const-string v1, ""

    invoke-static {p1, v4, v1}, Lkotlin/text/StringsKt__StringsKt;->substringAfter(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;

    move-result-object p1

    invoke-static {p1}, Lkotlin/text/StringsKt__StringsKt;->trim(Ljava/lang/CharSequence;)Ljava/lang/CharSequence;

    move-result-object p1

    invoke-virtual {p1}, Ljava/lang/Object;->toString()Ljava/lang/String;

    move-result-object v5

    const/16 v8, 0x18

    const/4 v9, 0x0

    const/4 v6, 0x0

    const/4 v7, 0x0

    move-object v2, p0

    move-object v4, v0

    .line 284
    invoke-static/range {v2 .. v9}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->loadDanmaku$default(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function1;ILjava/lang/Object;)V

    return-void
.end method

.method public final parseLrc(Ljava/lang/String;)Ljava/util/List;
    .registers 6

    .line 1484
    invoke-static {p1}, Lkotlin/text/StringsKt__StringsKt;->isBlank(Ljava/lang/CharSequence;)Z

    move-result p0

    if-nez p0, :cond_4c

    invoke-static {p1}, Lkotlin/text/StringsKt__StringsKt;->trimStart(Ljava/lang/CharSequence;)Ljava/lang/CharSequence;

    move-result-object p0

    invoke-virtual {p0}, Ljava/lang/Object;->toString()Ljava/lang/String;

    move-result-object p0

    const-string v0, "http://"

    const/4 v1, 0x0

    const/4 v2, 0x2

    const/4 v3, 0x0

    invoke-static {p0, v0, v1, v2, v3}, Lkotlin/text/StringsKt__StringsJVMKt;->startsWith$default(Ljava/lang/String;Ljava/lang/String;ZILjava/lang/Object;)Z

    move-result p0

    if-nez p0, :cond_4c

    invoke-static {p1}, Lkotlin/text/StringsKt__StringsKt;->trimStart(Ljava/lang/CharSequence;)Ljava/lang/CharSequence;

    move-result-object p0

    invoke-virtual {p0}, Ljava/lang/Object;->toString()Ljava/lang/String;

    move-result-object p0

    const-string v0, "https://"

    invoke-static {p0, v0, v1, v2, v3}, Lkotlin/text/StringsKt__StringsJVMKt;->startsWith$default(Ljava/lang/String;Ljava/lang/String;ZILjava/lang/Object;)Z

    move-result p0

    if-eqz p0, :cond_2a

    goto :goto_4c

    .line 1487
    :cond_2a
    new-instance p0, Lkotlin/text/Regex;

    const-string v0, "\\[(\\d{1,3}):(\\d{2})(?:[.:](\\d{1,3}))?\\]"

    invoke-direct {p0, v0}, Lkotlin/text/Regex;-><init>(Ljava/lang/String;)V

    .line 1488
    invoke-static {p1}, Lkotlin/text/StringsKt__StringsKt;->lineSequence(Ljava/lang/CharSequence;)Lkotlin/sequences/Sequence;

    move-result-object p1

    new-instance v0, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$53c8ea0117f4ca4a96439ee57b03c899;

    invoke-direct {v0, p0}, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$53c8ea0117f4ca4a96439ee57b03c899;-><init>(Lkotlin/text/Regex;)V

    invoke-static {p1, v0}, Lkotlin/sequences/SequencesKt___SequencesKt;->flatMap(Lkotlin/sequences/Sequence;Lkotlin/jvm/functions/Function1;)Lkotlin/sequences/Sequence;

    move-result-object p0

    .line 783
    new-instance p1, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$parseLrc$$inlined$sortedBy$1;

    invoke-direct {p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$parseLrc$$inlined$sortedBy$1;-><init>()V

    invoke-static {p0, p1}, Lkotlin/sequences/SequencesKt___SequencesKt;->sortedWith(Lkotlin/sequences/Sequence;Ljava/util/Comparator;)Lkotlin/sequences/Sequence;

    move-result-object p0

    .line 1500
    invoke-static {p0}, Lkotlin/sequences/SequencesKt___SequencesKt;->toList(Lkotlin/sequences/Sequence;)Ljava/util/List;

    move-result-object p0

    return-object p0

    .line 1485
    :cond_4c
    :goto_4c
    invoke-static {}, Lkotlin/collections/CollectionsKt__CollectionsKt;->emptyList()Ljava/util/List;

    move-result-object p0

    return-object p0
.end method

.method public final pause()V
    .registers 2

    const/4 v0, 0x0

    .line 697
    iput-boolean v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->pauseOnPrepared:Z

    .line 698
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lxyz/doikki/videoplayer/player/VideoView;->isPlaying()Z

    move-result v0

    if-eqz v0, :cond_10

    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {p0}, Lcom/github/tvbox/osc/player/MyVideoView;->pause()V

    :cond_10
    return-void
.end method

.method public final play()V
    .registers 3

    const/4 v0, 0x0

    .line 691
    iput-boolean v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->pauseOnPrepared:Z

    .line 692
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getMuted()Z

    move-result v1

    invoke-virtual {v0, v1}, Lxyz/doikki/videoplayer/player/VideoView;->setMute(Z)V

    .line 693
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lxyz/doikki/videoplayer/player/VideoView;->isPlaying()Z

    move-result v0

    if-nez v0, :cond_19

    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {p0}, Lcom/github/tvbox/osc/player/MyVideoView;->start()V

    :cond_19
    return-void
.end method

.method public final play(Lcom/github/tvbox/osc/mobile/data/PlayRequest;)V
    .registers 16

    const-string v0, "mobile"

    const-string v1, " \u00b7 "

    const/4 v2, 0x0

    .line 574
    invoke-static {v2}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v3

    .line 0
    invoke-virtual {p1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    .line 457
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getEngine()I

    move-result v4

    const/4 v5, 0x1

    if-ne v4, v5, :cond_16

    const-string v4, "ijk"

    goto :goto_1f

    :cond_16
    add-int/lit8 v4, v4, -0x3

    if-nez v4, :cond_1d

    const-string v4, "mpv"

    goto :goto_1f

    :cond_1d
    const-string v4, "media3"

    .line 458
    :goto_1f
    invoke-static {v4}, Lcom/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap;->hasCapability(Ljava/lang/String;)Z

    move-result v4

    if-nez v4, :cond_5b

    .line 459
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getEngine()I

    move-result p1

    if-ne p1, v5, :cond_2e

    const-string p1, "IJK"

    goto :goto_37

    :cond_2e
    add-int/lit8 p1, p1, -0x3

    if-nez p1, :cond_35

    const-string p1, "MPV"

    goto :goto_37

    :cond_35
    const-string p1, "Exo"

    :goto_37
    new-instance v0, Ljava/lang/StringBuilder;

    const-string v1, "\u5c1a\u672a\u5b89\u88c5 "

    invoke-direct {v0, v1}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v0, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const-string p1, " \u63d2\u4ef6\uff0c\u8bf7\u5230\u8bbe\u7f6e\u7684\u63d2\u4ef6\u7ba1\u7406\u4e2d\u81ea\u884c\u5b89\u88c5\u3002"

    invoke-virtual {v0, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p1

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setMessage(Ljava/lang/String;)V

    .line 460
    iget-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->appContext:Landroid/content/Context;

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getMessage()Ljava/lang/String;

    move-result-object p0

    invoke-static {p1, p0, v5}, Landroid/widget/Toast;->makeText(Landroid/content/Context;Ljava/lang/CharSequence;I)Landroid/widget/Toast;

    move-result-object p0

    invoke-virtual {p0}, Landroid/widget/Toast;->show()V

    return-void

    .line 463
    :cond_5b
    invoke-virtual {p0, v2, v5}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->updateWatchTime(ZZ)V

    .line 464
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->clearSubtitleOutput()V

    .line 465
    invoke-static {}, Lkotlin/collections/CollectionsKt__CollectionsKt;->emptyList()Ljava/util/List;

    move-result-object v4

    invoke-virtual {p0, v4}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setDiscChapters(Ljava/util/List;)V

    .line 466
    invoke-static {}, Lkotlin/collections/CollectionsKt__CollectionsKt;->emptyList()Ljava/util/List;

    move-result-object v4

    invoke-virtual {p0, v4}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setDiscEditions(Ljava/util/List;)V

    .line 467
    iget-object v4, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    .line 468
    iget-object v6, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->pendingLiveRefresh:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    const/4 v7, 0x0

    if-eqz v6, :cond_7b

    invoke-virtual {v6}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getTitle()Ljava/lang/String;

    move-result-object v6

    goto :goto_7c

    :cond_7b
    move-object v6, v7

    :goto_7c
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getTitle()Ljava/lang/String;

    move-result-object v8

    invoke-static {v6, v8}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z

    move-result v6

    .line 469
    iput-object v7, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->pendingLiveRefresh:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    if-nez v6, :cond_8a

    .line 470
    iput-boolean v2, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->liveRecoveryAttempted:Z

    .line 471
    :cond_8a
    iput-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    .line 472
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getParseFrom()Ljava/lang/String;

    move-result-object v6

    invoke-static {v6}, Lkotlin/text/StringsKt__StringsKt;->trim(Ljava/lang/CharSequence;)Ljava/lang/CharSequence;

    move-result-object v6

    invoke-virtual {v6}, Ljava/lang/Object;->toString()Ljava/lang/String;

    move-result-object v6

    invoke-virtual {p0, v6}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setParseFrom(Ljava/lang/String;)V

    .line 473
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getOrigin()Lcom/github/tvbox/osc/mobile/data/PlayOrigin;

    move-result-object v6

    if-eqz v6, :cond_a3

    move v6, v5

    goto :goto_a4

    :cond_a3
    move v6, v2

    :goto_a4
    invoke-virtual {p0, v6}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setCanReparse(Z)V

    .line 474
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getAutoplay()Z

    move-result v6

    if-eqz v6, :cond_c7

    if-eqz v4, :cond_b4

    invoke-virtual {v4}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getTitle()Ljava/lang/String;

    move-result-object v6

    goto :goto_b5

    :cond_b4
    move-object v6, v7

    :goto_b5
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getTitle()Ljava/lang/String;

    move-result-object v8

    invoke-static {v6, v8}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z

    move-result v6

    if-nez v6, :cond_c7

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getPlayToken()I

    move-result v6

    add-int/2addr v6, v5

    invoke-virtual {p0, v6}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setPlayToken(I)V

    .line 475
    :cond_c7
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getAutoplay()Z

    move-result v6

    xor-int/2addr v6, v5

    iput-boolean v6, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->pauseOnPrepared:Z

    .line 476
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getTitle()Ljava/lang/String;

    move-result-object v6

    invoke-virtual {p0, v6}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setTitle(Ljava/lang/String;)V

    .line 477
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getPoster()Ljava/lang/String;

    move-result-object v6

    invoke-static {v6}, Lkotlin/text/StringsKt__StringsKt;->trim(Ljava/lang/CharSequence;)Ljava/lang/CharSequence;

    move-result-object v6

    invoke-virtual {v6}, Ljava/lang/Object;->toString()Ljava/lang/String;

    move-result-object v6

    invoke-virtual {p0, v6}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setMediaPoster(Ljava/lang/String;)V

    .line 478
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getSinger()Ljava/lang/String;

    move-result-object v6

    invoke-static {v6}, Lkotlin/text/StringsKt__StringsKt;->trim(Ljava/lang/CharSequence;)Ljava/lang/CharSequence;

    move-result-object v6

    invoke-virtual {v6}, Ljava/lang/Object;->toString()Ljava/lang/String;

    move-result-object v6

    invoke-virtual {p0, v6}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setSinger(Ljava/lang/String;)V

    .line 479
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getLrc()Ljava/lang/String;

    move-result-object v6

    invoke-virtual {p0, v6}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->parseLrc(Ljava/lang/String;)Ljava/util/List;

    move-result-object v6

    iput-object v6, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->lyricLines:Ljava/util/List;

    .line 480
    const-string v6, ""

    invoke-virtual {p0, v6}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setCurrentLyric(Ljava/lang/String;)V

    .line 481
    iget-object v8, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->lyricLines:Ljava/util/List;

    invoke-static {v8}, Lkotlin/collections/CollectionsKt___CollectionsKt;->firstOrNull(Ljava/util/List;)Ljava/lang/Object;

    move-result-object v8

    check-cast v8, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$LyricLine;

    if-eqz v8, :cond_111

    invoke-virtual {v8}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$LyricLine;->getText()Ljava/lang/String;

    move-result-object v8

    goto :goto_112

    :cond_111
    move-object v8, v7

    :goto_112
    if-nez v8, :cond_115

    move-object v8, v6

    :cond_115
    invoke-virtual {p0, v8}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setNextLyric(Ljava/lang/String;)V

    .line 482
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getAudioOnly()Z

    move-result v8

    if-nez v8, :cond_12b

    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getUrl()Ljava/lang/String;

    move-result-object v8

    invoke-virtual {p0, v8}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->isAudioUrl(Ljava/lang/String;)Z

    move-result v8

    if-eqz v8, :cond_129

    goto :goto_12b

    :cond_129
    move v8, v2

    goto :goto_12c

    :cond_12b
    :goto_12b
    move v8, v5

    :goto_12c
    invoke-virtual {p0, v8}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setAudioOnly(Z)V

    .line 483
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->applyAudioOnlyView()V

    .line 484
    invoke-virtual {p0, v6}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setMessage(Ljava/lang/String;)V

    .line 485
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getParseFrom()Ljava/lang/String;

    move-result-object v8

    invoke-static {v8}, Lkotlin/text/StringsKt__StringsKt;->isBlank(Ljava/lang/CharSequence;)Z

    move-result v8

    if-nez v8, :cond_154

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getParseFrom()Ljava/lang/String;

    move-result-object v8

    new-instance v9, Ljava/lang/StringBuilder;

    const-string v10, "\u89e3\u6790\u6765\u81ea\uff1a"

    invoke-direct {v9, v10}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v9, v8}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v9}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v8

    invoke-virtual {p0, v8}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->toast(Ljava/lang/String;)V

    .line 486
    :cond_154
    iget-object v8, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->main:Landroid/os/Handler;

    iget-object v9, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->errorWatchdog:Ljava/lang/Runnable;

    invoke-virtual {v8, v9}, Landroid/os/Handler;->removeCallbacks(Ljava/lang/Runnable;)V

    .line 490
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->isLive()Z

    move-result v8

    const-wide/16 v9, 0x0

    if-nez v8, :cond_174

    sget-object v8, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->INSTANCE:Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;

    invoke-virtual {v8}, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->getResumeProgress()Z

    move-result v8

    if-eqz v8, :cond_174

    .line 491
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getStartPositionMs()J

    move-result-wide v11

    invoke-static {v11, v12, v9, v10}, Lkotlin/ranges/RangesKt___RangesKt;->coerceAtLeast(JJ)J

    move-result-wide v11

    goto :goto_175

    :cond_174
    move-wide v11, v9

    .line 490
    :goto_175
    iput-wide v11, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->resumePosition:J

    .line 498
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->isLive()Z

    move-result v8

    if-nez v8, :cond_1c1

    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getStartPositionMs()J

    move-result-wide v11

    cmp-long v8, v11, v9

    if-gtz v8, :cond_1c1

    if-eqz v4, :cond_1c1

    invoke-virtual {v4}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getHistoryApi()Ljava/lang/String;

    move-result-object v8

    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getHistoryApi()Ljava/lang/String;

    move-result-object v9

    invoke-static {v8, v9}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z

    move-result v8

    if-eqz v8, :cond_1c1

    invoke-virtual {v4}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getTitle()Ljava/lang/String;

    move-result-object v8

    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getTitle()Ljava/lang/String;

    move-result-object v9

    invoke-static {v8, v9}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z

    move-result v8

    if-eqz v8, :cond_1c1

    .line 499
    invoke-virtual {v4}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getUrl()Ljava/lang/String;

    move-result-object v4

    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getUrl()Ljava/lang/String;

    move-result-object v8

    invoke-static {v4, v8}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z

    move-result v4

    if-nez v4, :cond_1c1

    iget-object v4, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v4}, Lxyz/doikki/videoplayer/player/VideoView;->getCurrentPlayState()I

    move-result v4

    if-eqz v4, :cond_1c1

    .line 501
    iget-object v4, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v4}, Lcom/github/tvbox/osc/player/MyVideoView;->getCurrentPosition()J

    move-result-wide v8

    iput-wide v8, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->resumePosition:J

    .line 503
    :cond_1c1
    iget-object v4, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-static {v4}, Lcom/github/tvbox/osc/util/PlayerHelper;->updateCfg(Lxyz/doikki/videoplayer/player/VideoView;)V

    .line 504
    sget-object v4, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->INSTANCE:Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;

    invoke-virtual {v4}, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->getRender()I

    move-result v8

    iput v8, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->activeRender:I

    .line 506
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getCanMirror()Z

    move-result v8

    if-nez v8, :cond_1e0

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getMirrored()Z

    move-result v8

    if-eqz v8, :cond_1e0

    .line 507
    invoke-virtual {p0, v2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setMirrored(Z)V

    .line 508
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->applyFlip()V

    .line 510
    :cond_1e0
    iget-object v8, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v4}, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->getAudioFocus()Z

    move-result v4

    invoke-virtual {v8, v4}, Lxyz/doikki/videoplayer/player/VideoView;->setEnableAudioFocus(Z)V

    .line 511
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getUrl()Ljava/lang/String;

    move-result-object v4

    invoke-virtual {p0, v4}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->hintMeteredNetwork(Ljava/lang/String;)V

    const/4 v4, 0x2

    .line 514
    :try_start_1f1
    sget-object v8, Lkotlin/Result;->Companion:Lkotlin/Result$Companion;

    .line 515
    new-instance v8, Lcom/github/tvbox/osc/bean/VodInfo;

    invoke-direct {v8}, Lcom/github/tvbox/osc/bean/VodInfo;-><init>()V

    .line 516
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getTitle()Ljava/lang/String;

    move-result-object v9

    invoke-static {v9, v1, v7, v4, v7}, Lkotlin/text/StringsKt__StringsKt;->substringBefore$default(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;ILjava/lang/Object;)Ljava/lang/String;

    move-result-object v9

    invoke-static {v9}, Lkotlin/text/StringsKt__StringsKt;->trim(Ljava/lang/CharSequence;)Ljava/lang/CharSequence;

    move-result-object v9

    invoke-virtual {v9}, Ljava/lang/Object;->toString()Ljava/lang/String;

    move-result-object v9

    iput-object v9, v8, Lcom/github/tvbox/osc/bean/VodInfo;->name:Ljava/lang/String;

    .line 517
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getTitle()Ljava/lang/String;

    move-result-object v9

    invoke-static {v9, v1, v6}, Lkotlin/text/StringsKt__StringsKt;->substringAfter(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;

    move-result-object v9

    invoke-static {v9}, Lkotlin/text/StringsKt__StringsKt;->trim(Ljava/lang/CharSequence;)Ljava/lang/CharSequence;

    move-result-object v9

    invoke-virtual {v9}, Ljava/lang/Object;->toString()Ljava/lang/String;

    move-result-object v9

    .line 518
    new-instance v10, Lcom/github/tvbox/osc/bean/VodInfo$VodSeries;

    invoke-direct {v10}, Lcom/github/tvbox/osc/bean/VodInfo$VodSeries;-><init>()V

    .line 519
    iput-object v9, v10, Lcom/github/tvbox/osc/bean/VodInfo$VodSeries;->name:Ljava/lang/String;

    .line 520
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getUrl()Ljava/lang/String;

    move-result-object v9

    iput-object v9, v10, Lcom/github/tvbox/osc/bean/VodInfo$VodSeries;->url:Ljava/lang/String;

    .line 521
    iput-boolean v5, v10, Lcom/github/tvbox/osc/bean/VodInfo$VodSeries;->selected:Z

    .line 522
    iput-object v6, v8, Lcom/github/tvbox/osc/bean/VodInfo;->pic:Ljava/lang/String;

    .line 523
    iput-object v0, v8, Lcom/github/tvbox/osc/bean/VodInfo;->playFlag:Ljava/lang/String;

    .line 524
    iput v2, v8, Lcom/github/tvbox/osc/bean/VodInfo;->playIndex:I

    .line 525
    new-instance v9, Ljava/util/LinkedHashMap;

    invoke-direct {v9}, Ljava/util/LinkedHashMap;-><init>()V

    iput-object v9, v8, Lcom/github/tvbox/osc/bean/VodInfo;->seriesMap:Ljava/util/LinkedHashMap;

    .line 526
    invoke-static {v10}, Lkotlin/collections/CollectionsKt__CollectionsJVMKt;->listOf(Ljava/lang/Object;)Ljava/util/List;

    move-result-object v10

    invoke-interface {v9, v0, v10}, Ljava/util/Map;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    .line 527
    invoke-static {}, Lcom/github/tvbox/osc/base/App;->getInstance()Lcom/github/tvbox/osc/base/App;

    move-result-object v0

    invoke-virtual {v0, v8}, Lcom/github/tvbox/osc/base/App;->setVodInfo(Lcom/github/tvbox/osc/bean/VodInfo;)V

    .line 528
    sget-object v0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    .line 514
    invoke-static {v0}, Lkotlin/Result;->constructor-impl(Ljava/lang/Object;)Ljava/lang/Object;
    :try_end_249
    .catchall {:try_start_1f1 .. :try_end_249} :catchall_24a

    goto :goto_254

    :catchall_24a
    move-exception v0

    sget-object v8, Lkotlin/Result;->Companion:Lkotlin/Result$Companion;

    invoke-static {v0}, Lkotlin/ResultKt;->createFailure(Ljava/lang/Throwable;)Ljava/lang/Object;

    move-result-object v0

    invoke-static {v0}, Lkotlin/Result;->constructor-impl(Ljava/lang/Object;)Ljava/lang/Object;

    .line 532
    :goto_254
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lxyz/doikki/videoplayer/player/VideoView;->getCurrentPlayState()I

    move-result v0

    if-eqz v0, :cond_25f

    .line 533
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->releasePlayer()V

    .line 535
    :cond_25f
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->isLive()Z

    move-result v8

    invoke-virtual {v0, v8}, Lxyz/doikki/videoplayer/player/VideoView;->setLive(Z)V

    .line 536
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->isLive()Z

    move-result v8

    if-eqz v8, :cond_272

    move-object v8, v7

    goto :goto_274

    :cond_272
    iget-object v8, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->progress:Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$progress$1;

    :goto_274
    invoke-virtual {v0, v8}, Lxyz/doikki/videoplayer/player/VideoView;->setProgressManager(Lxyz/doikki/videoplayer/player/ProgressManager;)V

    .line 537
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getScale()I

    move-result v8

    invoke-virtual {v0, v8}, Lxyz/doikki/videoplayer/player/VideoView;->setScreenScaleType(I)V

    .line 538
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getHistoryApi()Ljava/lang/String;

    move-result-object v0

    iput-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->mediaHistoryApi:Ljava/lang/String;

    .line 539
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->progressKey(Lcom/github/tvbox/osc/mobile/data/PlayRequest;)Ljava/lang/String;

    move-result-object v8

    invoke-virtual {v0, v8}, Lxyz/doikki/videoplayer/player/VideoView;->setProgressKey(Ljava/lang/String;)V

    .line 540
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getHeaders()Ljava/util/Map;

    move-result-object v0

    new-instance v8, Ljava/lang/StringBuilder;

    const-string v9, "echo-play-headers: "

    invoke-direct {v8, v9}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v8, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/Object;)Ljava/lang/StringBuilder;

    invoke-virtual {v8}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v0

    const-string v8, "Tvbox-runtime"

    invoke-static {v8, v0}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I

    .line 541
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getUrl()Ljava/lang/String;

    move-result-object v8

    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getHeaders()Ljava/util/Map;

    move-result-object v9

    invoke-virtual {v0, v8, v9}, Lxyz/doikki/videoplayer/player/VideoView;->setUrl(Ljava/lang/String;Ljava/util/Map;)V

    .line 542
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lcom/github/tvbox/osc/player/MyVideoView;->start()V

    .line 544
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmakuView:Landroid/view/View;

    instance-of v8, v0, Lcom/github/tvbox/osc/player/danmu/FrameDanmakuView;

    if-eqz v8, :cond_2c1

    check-cast v0, Lcom/github/tvbox/osc/player/danmu/FrameDanmakuView;

    goto :goto_2c2

    :cond_2c1
    move-object v0, v7

    :goto_2c2
    if-eqz v0, :cond_2d2

    iget-object v8, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v8}, Lcom/github/tvbox/osc/player/MyVideoView;->getSurfaceView()Landroid/view/SurfaceView;

    move-result-object v8

    if-eqz v8, :cond_2ce

    move v8, v5

    goto :goto_2cf

    :cond_2ce
    move v8, v2

    :goto_2cf
    invoke-virtual {v0, v8}, Lcom/github/tvbox/osc/player/danmu/FrameDanmakuView;->setSurfaceMode(Z)V

    .line 546
    :cond_2d2
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->applyAudioOnlyView()V

    .line 548
    iget-boolean v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->pauseOnPrepared:Z

    if-eqz v0, :cond_2de

    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0, v5}, Lxyz/doikki/videoplayer/player/VideoView;->setMute(Z)V

    .line 550
    :cond_2de
    iget-boolean v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->pauseOnPrepared:Z

    if-eqz v0, :cond_2e5

    invoke-virtual {p0, v2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->primePause(I)V

    .line 554
    :cond_2e5
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getDanmaku()Ljava/lang/String;

    move-result-object v9

    .line 555
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getTitle()Ljava/lang/String;

    move-result-object v0

    invoke-static {v0, v1, v7, v4, v7}, Lkotlin/text/StringsKt__StringsKt;->substringBefore$default(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;ILjava/lang/Object;)Ljava/lang/String;

    move-result-object v0

    invoke-static {v0}, Lkotlin/text/StringsKt__StringsKt;->trim(Ljava/lang/CharSequence;)Ljava/lang/CharSequence;

    move-result-object v0

    invoke-virtual {v0}, Ljava/lang/Object;->toString()Ljava/lang/String;

    move-result-object v10

    .line 556
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getTitle()Ljava/lang/String;

    move-result-object v0

    invoke-static {v0, v1, v6}, Lkotlin/text/StringsKt__StringsKt;->substringAfter(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;

    move-result-object v0

    invoke-static {v0}, Lkotlin/text/StringsKt__StringsKt;->trim(Ljava/lang/CharSequence;)Ljava/lang/CharSequence;

    move-result-object v0

    invoke-virtual {v0}, Ljava/lang/Object;->toString()Ljava/lang/String;

    move-result-object v11

    .line 553
    new-instance v12, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$688c1359622a6788ba31aea19b91bcbb;

    invoke-direct {v12, p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$688c1359622a6788ba31aea19b91bcbb;-><init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Lcom/github/tvbox/osc/mobile/data/PlayRequest;)V

    new-instance v13, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$2ea327d22ae89f77017ffcf4e5396bf9;

    invoke-direct {v13, p1, p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$2ea327d22ae89f77017ffcf4e5396bf9;-><init>(Lcom/github/tvbox/osc/mobile/data/PlayRequest;Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Lcom/github/tvbox/osc/mobile/data/PlayRequest;)V

    move-object v8, p0

    invoke-virtual/range {v8 .. v13}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->loadDanmaku(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function1;)V

    .line 567
    invoke-static {v8, p1, v2, v4, v7}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->autoMatchDanmaku$default(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Lcom/github/tvbox/osc/mobile/data/PlayRequest;ZILjava/lang/Object;)V

    .line 569
    sget-object p0, Lcom/github/tvbox/osc/mobile/node/NodeJsSpiderService;->INSTANCE:Lcom/github/tvbox/osc/mobile/node/NodeJsSpiderService;

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/node/NodeJsSpiderService;->dispatchPendingDanmuPushIfAny()V

    .line 570
    invoke-static {}, Lcom/github/tvbox/osc/util/DanmuHelper;->isOpen()Z

    move-result p0

    invoke-virtual {v8, p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setDanmakuOn(Z)V

    .line 571
    iput-boolean v2, v8, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->introApplied:Z

    .line 572
    iput-boolean v2, v8, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->outroStopped:Z

    .line 573
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getTitle()Ljava/lang/String;

    move-result-object p0

    invoke-virtual {v8, p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->skipKey(Ljava/lang/String;)Ljava/lang/String;

    move-result-object p0

    .line 574
    new-instance v0, Ljava/lang/StringBuilder;

    const-string v1, "mobile_skip_intro_"

    invoke-direct {v0, v1}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v0, p0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v0

    invoke-static {v0, v3}, Lcom/orhanobut/hawk/Hawk;->get(Ljava/lang/String;Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v0

    invoke-virtual {v0}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    check-cast v0, Ljava/lang/Number;

    invoke-virtual {v0}, Ljava/lang/Number;->intValue()I

    move-result v0

    invoke-virtual {v8, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setSkipIntro(I)V

    .line 575
    new-instance v0, Ljava/lang/StringBuilder;

    const-string v2, "mobile_skip_outro_"

    invoke-direct {v0, v2}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v0, p0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p0

    invoke-static {p0, v3}, Lcom/orhanobut/hawk/Hawk;->get(Ljava/lang/String;Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object p0

    invoke-virtual {p0}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    check-cast p0, Ljava/lang/Number;

    invoke-virtual {p0}, Ljava/lang/Number;->intValue()I

    move-result p0

    invoke-virtual {v8, p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setSkipOutro(I)V

    .line 576
    invoke-virtual {v8}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSkipIntro()I

    move-result p0

    if-nez p0, :cond_3c0

    invoke-virtual {v8}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSkipOutro()I

    move-result p0

    if-nez p0, :cond_3c0

    .line 578
    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getTitle()Ljava/lang/String;

    move-result-object p0

    invoke-static {p0}, Lkotlin/text/StringsKt__StringsKt;->isBlank(Ljava/lang/CharSequence;)Z

    move-result v0

    if-eqz v0, :cond_388

    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getUrl()Ljava/lang/String;

    move-result-object p0

    .line 579
    :cond_388
    new-instance p1, Ljava/lang/StringBuilder;

    invoke-direct {p1, v1}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {p1, p0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {p1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p1

    invoke-static {p1, v3}, Lcom/orhanobut/hawk/Hawk;->get(Ljava/lang/String;Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object p1

    invoke-virtual {p1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    check-cast p1, Ljava/lang/Number;

    invoke-virtual {p1}, Ljava/lang/Number;->intValue()I

    move-result p1

    invoke-virtual {v8, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setSkipIntro(I)V

    .line 580
    new-instance p1, Ljava/lang/StringBuilder;

    invoke-direct {p1, v2}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {p1, p0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {p1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p0

    invoke-static {p0, v3}, Lcom/orhanobut/hawk/Hawk;->get(Ljava/lang/String;Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object p0

    invoke-virtual {p0}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    check-cast p0, Ljava/lang/Number;

    invoke-virtual {p0}, Ljava/lang/Number;->intValue()I

    move-result p0

    invoke-virtual {v8, p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setSkipOutro(I)V

    .line 583
    :cond_3c0
    :try_start_3c0
    const-string p0, "mobile_play_repeat"

    const-string p1, "Order"

    invoke-static {p0, p1}, Lcom/orhanobut/hawk/Hawk;->get(Ljava/lang/String;Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object p0

    invoke-virtual {p0}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    check-cast p0, Ljava/lang/String;

    invoke-static {p0}, Lcom/github/tvbox/osc/mobile/ui/player/RepeatMode;->valueOf(Ljava/lang/String;)Lcom/github/tvbox/osc/mobile/ui/player/RepeatMode;

    move-result-object p0

    .line 582
    invoke-static {p0}, Lkotlin/Result;->constructor-impl(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object p0
    :try_end_3d5
    .catchall {:try_start_3c0 .. :try_end_3d5} :catchall_3d6

    goto :goto_3e2

    :catchall_3d6
    move-exception v0

    move-object p0, v0

    sget-object p1, Lkotlin/Result;->Companion:Lkotlin/Result$Companion;

    invoke-static {p0}, Lkotlin/ResultKt;->createFailure(Ljava/lang/Throwable;)Ljava/lang/Object;

    move-result-object p0

    invoke-static {p0}, Lkotlin/Result;->constructor-impl(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object p0

    .line 584
    :goto_3e2
    sget-object p1, Lcom/github/tvbox/osc/mobile/ui/player/RepeatMode;->Order:Lcom/github/tvbox/osc/mobile/ui/player/RepeatMode;

    invoke-static {p0}, Lkotlin/Result;->isFailure-impl(Ljava/lang/Object;)Z

    move-result v0

    if-eqz v0, :cond_3eb

    move-object p0, p1

    :cond_3eb
    check-cast p0, Lcom/github/tvbox/osc/mobile/ui/player/RepeatMode;

    .line 582
    invoke-virtual {v8, p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setRepeat(Lcom/github/tvbox/osc/mobile/ui/player/RepeatMode;)V

    .line 585
    iget-object p0, v8, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->main:Landroid/os/Handler;

    iget-object p1, v8, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->ticker:Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$ticker$1;

    invoke-virtual {p0, p1}, Landroid/os/Handler;->removeCallbacks(Ljava/lang/Runnable;)V

    .line 586
    iget-object p0, v8, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->main:Landroid/os/Handler;

    iget-object p1, v8, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->ticker:Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$ticker$1;

    invoke-virtual {p0, p1}, Landroid/os/Handler;->post(Ljava/lang/Runnable;)Z

    return-void
.end method

.method public final playerInfo()Ljava/util/List;
    .registers 18

    move-object/from16 v0, p0

    .line 1673
    iget-object v1, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v1}, Lcom/github/tvbox/osc/player/MyVideoView;->getMediaPlayer()Lxyz/doikki/videoplayer/player/AbstractPlayer;

    move-result-object v1

    .line 1674
    iget-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v2}, Lcom/github/tvbox/osc/player/MyVideoView;->getVideoSize()[I

    move-result-object v2

    .line 1675
    sget-object v3, Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;->Video:Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;

    invoke-virtual {v0, v3}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->tracks(Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;)Ljava/util/List;

    move-result-object v3

    .line 296
    invoke-interface {v3}, Ljava/lang/Iterable;->iterator()Ljava/util/Iterator;

    move-result-object v3

    :cond_18
    invoke-interface {v3}, Ljava/util/Iterator;->hasNext()Z

    move-result v4

    const/4 v5, 0x0

    if-eqz v4, :cond_2b

    invoke-interface {v3}, Ljava/util/Iterator;->next()Ljava/lang/Object;

    move-result-object v4

    move-object v6, v4

    check-cast v6, Lcom/github/tvbox/osc/player/TrackInfoBean;

    .line 1675
    iget-boolean v6, v6, Lcom/github/tvbox/osc/player/TrackInfoBean;->selected:Z

    if-eqz v6, :cond_18

    goto :goto_2c

    :cond_2b
    move-object v4, v5

    :goto_2c
    check-cast v4, Lcom/github/tvbox/osc/player/TrackInfoBean;

    if-eqz v4, :cond_35

    invoke-static {v4}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSheetsKt;->label(Lcom/github/tvbox/osc/player/TrackInfoBean;)Ljava/lang/String;

    move-result-object v3

    goto :goto_36

    :cond_35
    move-object v3, v5

    :goto_36
    const-string v4, ""

    if-nez v3, :cond_3b

    move-object v3, v4

    .line 1677
    :cond_3b
    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getEngine()I

    move-result v6

    const/4 v7, 0x1

    if-ne v6, v7, :cond_45

    const-string v6, "IJK"

    goto :goto_4e

    :cond_45
    add-int/lit8 v6, v6, -0x3

    if-nez v6, :cond_4c

    const-string v6, "MPV"

    goto :goto_4e

    :cond_4c
    const-string v6, "EXO"

    :goto_4e
    const-string v8, "\u5185\u6838"

    invoke-static {v8, v6}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object v9

    if-eqz v2, :cond_74

    .line 1678
    array-length v6, v2

    const/4 v8, 0x2

    if-lt v6, v8, :cond_74

    const/4 v6, 0x0

    aget v6, v2, v6

    aget v2, v2, v7

    new-instance v7, Ljava/lang/StringBuilder;

    invoke-direct {v7}, Ljava/lang/StringBuilder;-><init>()V

    invoke-virtual {v7, v6}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    const-string v6, "x"

    invoke-virtual {v7, v6}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v7, v2}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    invoke-virtual {v7}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v2

    goto :goto_76

    :cond_74
    const-string v2, "\u672a\u77e5"

    :goto_76
    const-string v6, "\u5206\u8fa8\u7387"

    invoke-static {v6, v2}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object v10

    .line 1679
    invoke-static {v3}, Lkotlin/text/StringsKt__StringsKt;->isBlank(Ljava/lang/CharSequence;)Z

    move-result v2

    if-eqz v2, :cond_84

    const-string v3, "\u9ed8\u8ba4"

    :cond_84
    const-string v2, "\u89c6\u8f68"

    invoke-static {v2, v3}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object v11

    .line 1680
    sget-object v2, Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;->Audio:Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;

    invoke-virtual {v0, v2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->tracks(Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;)Ljava/util/List;

    move-result-object v2

    invoke-interface {v2}, Ljava/util/List;->size()I

    move-result v2

    new-instance v3, Ljava/lang/StringBuilder;

    invoke-direct {v3}, Ljava/lang/StringBuilder;-><init>()V

    invoke-virtual {v3, v2}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    const-string v2, " \u6761"

    invoke-virtual {v3, v2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v3}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v3

    const-string v6, "\u97f3\u8f68"

    invoke-static {v6, v3}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object v12

    .line 1681
    sget-object v3, Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;->Subtitle:Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;

    invoke-virtual {v0, v3}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->tracks(Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;)Ljava/util/List;

    move-result-object v3

    invoke-interface {v3}, Ljava/util/List;->size()I

    move-result v3

    new-instance v6, Ljava/lang/StringBuilder;

    invoke-direct {v6}, Ljava/lang/StringBuilder;-><init>()V

    invoke-virtual {v6, v3}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    invoke-virtual {v6, v2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v6}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v2

    const-string v3, "\u5b57\u5e55"

    invoke-static {v3, v2}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object v13

    .line 1682
    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSpeed()F

    move-result v2

    invoke-static {v2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerHostKt;->formatSpeedLabel(F)Ljava/lang/String;

    move-result-object v2

    const-string v3, "\u500d\u901f"

    invoke-static {v3, v2}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object v14

    .line 1683
    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getBuffered()I

    move-result v2

    new-instance v3, Ljava/lang/StringBuilder;

    invoke-direct {v3}, Ljava/lang/StringBuilder;-><init>()V

    invoke-virtual {v3, v2}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    const-string v2, "%"

    invoke-virtual {v3, v2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v3}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v2

    const-string v3, "\u7f13\u51b2"

    invoke-static {v3, v2}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object v15

    .line 1684
    iget-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    if-eqz v2, :cond_fc

    invoke-virtual {v2}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getUrl()Ljava/lang/String;

    move-result-object v2

    goto :goto_fd

    :cond_fc
    move-object v2, v5

    :goto_fd
    if-nez v2, :cond_100

    goto :goto_101

    :cond_100
    move-object v4, v2

    :goto_101
    const-string v2, "\u5730\u5740"

    invoke-static {v2, v4}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object v16

    filled-new-array/range {v9 .. v16}, [Lkotlin/Pair;

    move-result-object v2

    .line 1676
    invoke-static {v2}, Lkotlin/collections/CollectionsKt__CollectionsKt;->listOf([Ljava/lang/Object;)Ljava/util/List;

    move-result-object v2

    .line 1685
    invoke-virtual {v0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->installedExo(Lxyz/doikki/videoplayer/player/AbstractPlayer;)Lcom/github/tvbox/osc/player/ExoPlayer;

    move-result-object v0

    if-eqz v0, :cond_119

    invoke-virtual {v0}, Lxyz/doikki/videoplayer/exo/ExoMediaPlayer;->getPlaybackDiagnostics()Ljava/util/Map;

    move-result-object v5

    :cond_119
    if-nez v5, :cond_11f

    invoke-static {}, Lkotlin/collections/MapsKt__MapsKt;->emptyMap()Ljava/util/Map;

    move-result-object v5

    .line 129
    :cond_11f
    new-instance v0, Ljava/util/ArrayList;

    invoke-interface {v5}, Ljava/util/Map;->size()I

    move-result v1

    invoke-direct {v0, v1}, Ljava/util/ArrayList;-><init>(I)V

    .line 158
    invoke-interface {v5}, Ljava/util/Map;->entrySet()Ljava/util/Set;

    move-result-object v1

    invoke-interface {v1}, Ljava/util/Set;->iterator()Ljava/util/Iterator;

    move-result-object v1

    :goto_130
    invoke-interface {v1}, Ljava/util/Iterator;->hasNext()Z

    move-result v3

    if-eqz v3, :cond_14c

    invoke-interface {v1}, Ljava/util/Iterator;->next()Ljava/lang/Object;

    move-result-object v3

    check-cast v3, Ljava/util/Map$Entry;

    .line 1685
    invoke-interface {v3}, Ljava/util/Map$Entry;->getKey()Ljava/lang/Object;

    move-result-object v4

    invoke-interface {v3}, Ljava/util/Map$Entry;->getValue()Ljava/lang/Object;

    move-result-object v3

    invoke-static {v4, v3}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object v3

    .line 159
    invoke-interface {v0, v3}, Ljava/util/Collection;->add(Ljava/lang/Object;)Z

    goto :goto_130

    .line 1676
    :cond_14c
    invoke-static {v2, v0}, Lkotlin/collections/CollectionsKt___CollectionsKt;->plus(Ljava/util/Collection;Ljava/lang/Iterable;)Ljava/util/List;

    move-result-object v0

    return-object v0
.end method

.method public final previewDanmakuSettings(IFFFI)V
    .registers 13

    .line 949
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmuController:Lcom/github/tvbox/osc/player/danmu/DanmuController;

    if-eqz v0, :cond_11

    invoke-static {}, Lcom/github/tvbox/osc/util/DanmuHelper;->getMargin()I

    move-result v6

    move v1, p1

    move v4, p2

    move v2, p3

    move v3, p4

    move v5, p5

    invoke-interface/range {v0 .. v6}, Lcom/github/tvbox/osc/player/danmu/DanmuController;->applyLiveSettings(IFFFII)V

    goto :goto_16

    :cond_11
    move v1, p1

    move v4, p2

    move v2, p3

    move v3, p4

    move v5, p5

    .line 950
    :goto_16
    invoke-virtual {p0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setDanmakuLines(I)V

    .line 951
    invoke-virtual {p0, v4}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setDanmakuScale(F)V

    .line 952
    invoke-virtual {p0, v2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setDanmakuSpeed(F)V

    .line 953
    invoke-virtual {p0, v3}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setDanmakuAlpha(F)V

    .line 954
    invoke-virtual {p0, v5}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setDanmakuStroke(I)V

    return-void
.end method

.method public final primePause(I)V
    .registers 4

    .line 657
    iget-boolean v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->pauseOnPrepared:Z

    if-nez v0, :cond_5

    return-void

    :cond_5
    const/16 v0, 0x28

    if-le p1, v0, :cond_d

    const/4 p1, 0x0

    .line 659
    iput-boolean p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->pauseOnPrepared:Z

    return-void

    .line 662
    :cond_d
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->main:Landroid/os/Handler;

    new-instance v1, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$fa05268a0649dc39fde10f06516f3069;

    invoke-direct {v1, p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$fa05268a0649dc39fde10f06516f3069;-><init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;I)V

    const-wide/16 p0, 0x12c

    invoke-virtual {v0, v1, p0, p1}, Landroid/os/Handler;->postDelayed(Ljava/lang/Runnable;J)Z

    return-void
.end method

.method public final progressKey(Lcom/github/tvbox/osc/mobile/data/PlayRequest;)Ljava/lang/String;
    .registers 4

    .line 301
    sget-object p0, Lokio/ByteString;->Companion:Lokio/ByteString$Companion;

    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getHistoryApi()Ljava/lang/String;

    move-result-object v0

    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getUrl()Ljava/lang/String;

    move-result-object p1

    new-instance v1, Ljava/lang/StringBuilder;

    invoke-direct {v1}, Ljava/lang/StringBuilder;-><init>()V

    invoke-virtual {v1, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const-string v0, "\u0000"

    invoke-virtual {v1, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v1, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p1

    invoke-virtual {p0, p1}, Lokio/ByteString$Companion;->encodeUtf8(Ljava/lang/String;)Lokio/ByteString;

    move-result-object p0

    invoke-virtual {p0}, Lokio/ByteString;->sha256()Lokio/ByteString;

    move-result-object p0

    invoke-virtual {p0}, Lokio/ByteString;->hex()Ljava/lang/String;

    move-result-object p0

    new-instance p1, Ljava/lang/StringBuilder;

    const-string v0, "vod-progress:"

    invoke-direct {p1, v0}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {p1, p0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {p1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p0

    return-object p0
.end method

.method public final refreshDanmakuStyle()V
    .registers 1

    .line 941
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmuController:Lcom/github/tvbox/osc/player/danmu/DanmuController;

    if-eqz p0, :cond_7

    invoke-interface {p0}, Lcom/github/tvbox/osc/player/danmu/DanmuController;->applyStyleSettings()V

    :cond_7
    return-void
.end method

.method public final refreshLivePlayback()Z
    .registers 5

    .line 1527
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    const/4 v1, 0x0

    if-eqz v0, :cond_45

    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->isLive()Z

    move-result v2

    const/4 v3, 0x0

    if-eqz v2, :cond_d

    goto :goto_e

    :cond_d
    move-object v0, v3

    :goto_e
    if-nez v0, :cond_11

    goto :goto_45

    .line 1528
    :cond_11
    iget-object v2, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->onRefreshLive:Lkotlin/jvm/functions/Function1;

    if-nez v2, :cond_16

    return v1

    .line 1529
    :cond_16
    iput-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->pendingLiveRefresh:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    .line 1530
    invoke-interface {v2, v0}, Lkotlin/jvm/functions/Function1;->invoke(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v2

    check-cast v2, Ljava/lang/Boolean;

    invoke-virtual {v2}, Ljava/lang/Boolean;->booleanValue()Z

    move-result v2

    if-nez v2, :cond_27

    .line 1531
    iput-object v3, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->pendingLiveRefresh:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    return v1

    .line 1536
    :cond_27
    iget-object v1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->pendingLiveRefresh:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    const/4 v2, 0x1

    if-ne v1, v0, :cond_44

    iget-object v1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    if-eq v1, v0, :cond_31

    goto :goto_44

    .line 1537
    :cond_31
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->main:Landroid/os/Handler;

    iget-object v1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->errorWatchdog:Ljava/lang/Runnable;

    invoke-virtual {v0, v1}, Landroid/os/Handler;->removeCallbacks(Ljava/lang/Runnable;)V

    .line 1538
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->releasePlayer()V

    const-wide/16 v0, 0x0

    .line 1539
    iput-wide v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->resumePosition:J

    .line 1540
    const-string v0, "\u6b63\u5728\u91cd\u65b0\u83b7\u53d6\u76f4\u64ad\u5730\u5740\u2026"

    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setMessage(Ljava/lang/String;)V

    :cond_44
    :goto_44
    return v2

    :cond_45
    :goto_45
    return v1
.end method

.method public final release()V
    .registers 4

    const/4 v0, 0x0

    .line 1264
    iput-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->onRefreshLive:Lkotlin/jvm/functions/Function1;

    .line 1265
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->clearSubtitleOutput()V

    .line 1266
    sget-object v1, Ljava/lang/Boolean;->FALSE:Ljava/lang/Boolean;

    invoke-virtual {p0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setBackgroundPlayback(Ljava/lang/Boolean;)V

    .line 1267
    sget-object v1, Lcom/github/tvbox/osc/mobile/ui/player/BackgroundPlaybackService;->Companion:Lcom/github/tvbox/osc/mobile/ui/player/BackgroundPlaybackService$Companion;

    iget-object v2, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->appContext:Landroid/content/Context;

    invoke-virtual {v2}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    invoke-virtual {v1, v2, p0}, Lcom/github/tvbox/osc/mobile/ui/player/BackgroundPlaybackService$Companion;->disable(Landroid/content/Context;Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V

    .line 1268
    :try_start_15
    sget-object v1, Lkotlin/Result;->Companion:Lkotlin/Result$Companion;

    iget-object v1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->appContext:Landroid/content/Context;

    iget-object v2, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->noisyReceiver:Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$noisyReceiver$1;

    invoke-virtual {v1, v2}, Landroid/content/Context;->unregisterReceiver(Landroid/content/BroadcastReceiver;)V

    sget-object v1, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    invoke-static {v1}, Lkotlin/Result;->constructor-impl(Ljava/lang/Object;)Ljava/lang/Object;
    :try_end_23
    .catchall {:try_start_15 .. :try_end_23} :catchall_24

    goto :goto_2e

    :catchall_24
    move-exception v1

    sget-object v2, Lkotlin/Result;->Companion:Lkotlin/Result$Companion;

    invoke-static {v1}, Lkotlin/ResultKt;->createFailure(Ljava/lang/Throwable;)Ljava/lang/Object;

    move-result-object v1

    invoke-static {v1}, Lkotlin/Result;->constructor-impl(Ljava/lang/Object;)Ljava/lang/Object;

    .line 1269
    :goto_2e
    iget-object v1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->ioScope:Lkotlinx/coroutines/CoroutineScope;

    const/4 v2, 0x1

    invoke-static {v1, v0, v2, v0}, Lkotlinx/coroutines/CoroutineScopeKt;->cancel$default(Lkotlinx/coroutines/CoroutineScope;Ljava/util/concurrent/CancellationException;ILjava/lang/Object;)V

    .line 1270
    iget-object v1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->wsDanmaku:Lcom/github/tvbox/osc/mobile/ui/player/WsDanmakuService;

    if-eqz v1, :cond_3b

    invoke-virtual {v1}, Lcom/github/tvbox/osc/mobile/ui/player/WsDanmakuService;->close()V

    .line 1271
    :cond_3b
    iput-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->wsDanmaku:Lcom/github/tvbox/osc/mobile/ui/player/WsDanmakuService;

    .line 1272
    invoke-static {}, Lorg/greenrobot/eventbus/EventBus;->getDefault()Lorg/greenrobot/eventbus/EventBus;

    move-result-object v1

    invoke-virtual {v1, p0}, Lorg/greenrobot/eventbus/EventBus;->unregister(Ljava/lang/Object;)V

    .line 1273
    iget-object v1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->main:Landroid/os/Handler;

    invoke-virtual {v1, v0}, Landroid/os/Handler;->removeCallbacksAndMessages(Ljava/lang/Object;)V

    .line 1274
    iget-object v1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmuController:Lcom/github/tvbox/osc/player/danmu/DanmuController;

    if-eqz v1, :cond_50

    invoke-interface {v1}, Lcom/github/tvbox/osc/player/danmu/DanmuController;->destroy()V

    .line 1275
    :cond_50
    iput-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmuController:Lcom/github/tvbox/osc/player/danmu/DanmuController;

    .line 1276
    :try_start_52
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleView:Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;

    invoke-virtual {v0}, Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;->destroy()V

    sget-object v0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    invoke-static {v0}, Lkotlin/Result;->constructor-impl(Ljava/lang/Object;)Ljava/lang/Object;
    :try_end_5c
    .catchall {:try_start_52 .. :try_end_5c} :catchall_5d

    goto :goto_67

    :catchall_5d
    move-exception v0

    sget-object v1, Lkotlin/Result;->Companion:Lkotlin/Result$Companion;

    invoke-static {v0}, Lkotlin/ResultKt;->createFailure(Ljava/lang/Throwable;)Ljava/lang/Object;

    move-result-object v0

    invoke-static {v0}, Lkotlin/Result;->constructor-impl(Ljava/lang/Object;)Ljava/lang/Object;

    .line 1277
    :goto_67
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->releasePlayer()V

    return-void
.end method

.method public final releasePlayer()V
    .registers 3

    invoke-direct {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->clearMpvTracks()V

    const/4 v0, 0x0

    const/4 v1, 0x1

    .line 1765
    invoke-virtual {p0, v0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->updateWatchTime(ZZ)V

    .line 1766
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {p0}, Lcom/github/tvbox/osc/player/MyVideoView;->release()V

    return-void
.end method

.method public final reload()V
    .registers 22

    move-object/from16 v0, p0

    .line 1518
    iget-object v1, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    if-nez v1, :cond_7

    goto :goto_10

    :cond_7
    const/4 v2, 0x0

    .line 1519
    iput-boolean v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->liveRecoveryAttempted:Z

    .line 1520
    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->refreshLivePlayback()Z

    move-result v2

    if-eqz v2, :cond_11

    :goto_10
    return-void

    .line 1521
    :cond_11
    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->releasePlayer()V

    .line 1522
    invoke-virtual {v1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->isLive()Z

    move-result v2

    if-nez v2, :cond_25

    iget-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->progress:Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$progress$1;

    invoke-virtual {v0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->progressKey(Lcom/github/tvbox/osc/mobile/data/PlayRequest;)Ljava/lang/String;

    move-result-object v3

    const-wide/16 v4, 0x0

    invoke-virtual {v2, v3, v4, v5}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$progress$1;->saveProgress(Ljava/lang/String;J)V

    :cond_25
    const v19, 0xfbff

    const/16 v20, 0x0

    const/4 v2, 0x0

    const/4 v3, 0x0

    const/4 v4, 0x0

    const/4 v5, 0x0

    const/4 v6, 0x0

    const/4 v7, 0x0

    const/4 v8, 0x0

    const/4 v9, 0x0

    const/4 v10, 0x0

    const/4 v11, 0x0

    const-wide/16 v12, 0x0

    const/4 v14, 0x0

    const/4 v15, 0x0

    const/16 v16, 0x0

    const/16 v17, 0x0

    const/16 v18, 0x0

    .line 1523
    invoke-static/range {v1 .. v20}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->copy$default(Lcom/github/tvbox/osc/mobile/data/PlayRequest;Ljava/lang/String;Ljava/lang/String;Ljava/util/Map;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;ZZJILjava/lang/String;Lcom/github/tvbox/osc/mobile/data/PlayOrigin;ZLjava/lang/String;ILjava/lang/Object;)Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    move-result-object v1

    invoke-virtual {v0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->play(Lcom/github/tvbox/osc/mobile/data/PlayRequest;)V

    return-void
.end method

.method public final reparse$app_mobile(Lcom/github/tvbox/osc/mobile/data/push/MobilePlayResolver$ParseTarget;)V
    .registers 15

    invoke-virtual {p1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    .line 1561
    iget-object v3, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    if-nez v3, :cond_8

    goto :goto_1a

    .line 1562
    :cond_8
    invoke-virtual {v3}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getOrigin()Lcom/github/tvbox/osc/mobile/data/PlayOrigin;

    move-result-object v2

    if-nez v2, :cond_14

    .line 1564
    const-string p1, "\u5f53\u524d\u5730\u5740\u4e0d\u652f\u6301\u6362\u89e3\u6790"

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->toast(Ljava/lang/String;)V

    return-void

    .line 1567
    :cond_14
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getReparseBusy()Z

    move-result v0

    if-eqz v0, :cond_1b

    :goto_1a
    return-void

    :cond_1b
    const/4 v0, 0x1

    .line 1568
    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setReparseBusy(Z)V

    .line 1569
    const-string v0, "\u6b63\u5728\u89e3\u6790\u2026"

    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->toast(Ljava/lang/String;)V

    .line 1570
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lcom/github/tvbox/osc/player/MyVideoView;->getCurrentPosition()J

    move-result-wide v5

    .line 1571
    iget-object v8, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->ioScope:Lkotlinx/coroutines/CoroutineScope;

    new-instance v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$reparse$1;

    const/4 v7, 0x0

    move-object v1, p0

    move-object v4, p1

    invoke-direct/range {v0 .. v7}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$reparse$1;-><init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Lcom/github/tvbox/osc/mobile/data/PlayOrigin;Lcom/github/tvbox/osc/mobile/data/PlayRequest;Lcom/github/tvbox/osc/mobile/data/push/MobilePlayResolver$ParseTarget;JLkotlin/coroutines/Continuation;)V

    const/4 v11, 0x3

    const/4 v12, 0x0

    move-object v7, v8

    const/4 v8, 0x0

    const/4 v9, 0x0

    move-object v10, v0

    invoke-static/range {v7 .. v12}, Lkotlinx/coroutines/BuildersKt;->launch$default(Lkotlinx/coroutines/CoroutineScope;Lkotlin/coroutines/CoroutineContext;Lkotlinx/coroutines/CoroutineStart;Lkotlin/jvm/functions/Function2;ILjava/lang/Object;)Lkotlinx/coroutines/Job;

    return-void
.end method

.method public final requestHeaders()Ljava/util/List;
    .registers 4

    .line 884
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    if-eqz p0, :cond_37

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getHeaders()Ljava/util/Map;

    move-result-object p0

    if-eqz p0, :cond_37

    .line 129
    new-instance v0, Ljava/util/ArrayList;

    invoke-interface {p0}, Ljava/util/Map;->size()I

    move-result v1

    invoke-direct {v0, v1}, Ljava/util/ArrayList;-><init>(I)V

    .line 158
    invoke-interface {p0}, Ljava/util/Map;->entrySet()Ljava/util/Set;

    move-result-object p0

    invoke-interface {p0}, Ljava/util/Set;->iterator()Ljava/util/Iterator;

    move-result-object p0

    :goto_1b
    invoke-interface {p0}, Ljava/util/Iterator;->hasNext()Z

    move-result v1

    if-eqz v1, :cond_38

    invoke-interface {p0}, Ljava/util/Iterator;->next()Ljava/lang/Object;

    move-result-object v1

    check-cast v1, Ljava/util/Map$Entry;

    .line 884
    invoke-interface {v1}, Ljava/util/Map$Entry;->getKey()Ljava/lang/Object;

    move-result-object v2

    invoke-interface {v1}, Ljava/util/Map$Entry;->getValue()Ljava/lang/Object;

    move-result-object v1

    invoke-static {v2, v1}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object v1

    .line 159
    invoke-interface {v0, v1}, Ljava/util/Collection;->add(Ljava/lang/Object;)Z

    goto :goto_1b

    :cond_37
    const/4 v0, 0x0

    :cond_38
    if-nez v0, :cond_3f

    .line 884
    invoke-static {}, Lkotlin/collections/CollectionsKt__CollectionsKt;->emptyList()Ljava/util/List;

    move-result-object p0

    return-object p0

    :cond_3f
    return-object v0
.end method

.method public final saveScreenshot(Landroid/graphics/Bitmap;)V
    .registers 4

    .line 1416
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->main:Landroid/os/Handler;

    new-instance v1, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$51f56bebcb6a1ccbdc485ae5b386c29f;

    invoke-direct {v1, p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$51f56bebcb6a1ccbdc485ae5b386c29f;-><init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Landroid/graphics/Bitmap;)V

    invoke-virtual {v0, v1}, Landroid/os/Handler;->post(Ljava/lang/Runnable;)Z

    return-void
.end method

.method public final saveToGallery(Landroid/graphics/Bitmap;)Z
    .registers 6

    .line 1424
    invoke-static {}, Ljava/lang/System;->currentTimeMillis()J

    move-result-wide v0

    new-instance v2, Ljava/lang/StringBuilder;

    const-string v3, "koreplay_"

    invoke-direct {v2, v3}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v2, v0, v1}, Ljava/lang/StringBuilder;->append(J)Ljava/lang/StringBuilder;

    const-string v0, ".jpg"

    invoke-virtual {v2, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v2}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v0

    .line 1425
    new-instance v1, Landroid/content/ContentValues;

    invoke-direct {v1}, Landroid/content/ContentValues;-><init>()V

    .line 1426
    const-string v2, "_display_name"

    invoke-virtual {v1, v2, v0}, Landroid/content/ContentValues;->put(Ljava/lang/String;Ljava/lang/String;)V

    .line 1427
    const-string v0, "mime_type"

    const-string v2, "image/jpeg"

    invoke-virtual {v1, v0, v2}, Landroid/content/ContentValues;->put(Ljava/lang/String;Ljava/lang/String;)V

    .line 1428
    sget v0, Landroid/os/Build$VERSION;->SDK_INT:I

    const/16 v2, 0x1d

    if-lt v0, v2, :cond_46

    .line 1431
    sget-object v0, Landroid/os/Environment;->DIRECTORY_PICTURES:Ljava/lang/String;

    new-instance v2, Ljava/lang/StringBuilder;

    invoke-direct {v2}, Ljava/lang/StringBuilder;-><init>()V

    invoke-virtual {v2, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const-string v0, "/KoreOwn_"

    invoke-virtual {v2, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v2}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v0

    .line 1429
    const-string v2, "relative_path"

    invoke-virtual {v1, v2, v0}, Landroid/content/ContentValues;->put(Ljava/lang/String;Ljava/lang/String;)V

    .line 1435
    :cond_46
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->appContext:Landroid/content/Context;

    invoke-virtual {v0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v0

    .line 1436
    sget-object v2, Landroid/provider/MediaStore$Images$Media;->EXTERNAL_CONTENT_URI:Landroid/net/Uri;

    .line 1435
    invoke-virtual {v0, v2, v1}, Landroid/content/ContentResolver;->insert(Landroid/net/Uri;Landroid/content/ContentValues;)Landroid/net/Uri;

    move-result-object v0

    const/4 v1, 0x0

    if-nez v0, :cond_56

    return v1

    .line 1439
    :cond_56
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->appContext:Landroid/content/Context;

    invoke-virtual {p0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object p0

    invoke-virtual {p0, v0}, Landroid/content/ContentResolver;->openOutputStream(Landroid/net/Uri;)Ljava/io/OutputStream;

    move-result-object p0

    if-eqz p0, :cond_76

    .line 1440
    :try_start_62
    sget-object v0, Landroid/graphics/Bitmap$CompressFormat;->JPEG:Landroid/graphics/Bitmap$CompressFormat;

    const/16 v1, 0x5c

    invoke-virtual {p1, v0, v1, p0}, Landroid/graphics/Bitmap;->compress(Landroid/graphics/Bitmap$CompressFormat;ILjava/io/OutputStream;)Z
    :try_end_69
    .catchall {:try_start_62 .. :try_end_69} :catchall_6f

    const/4 p1, 0x0

    .line 1439
    invoke-static {p0, p1}, Lkotlin/io/CloseableKt;->closeFinally(Ljava/io/Closeable;Ljava/lang/Throwable;)V

    const/4 p0, 0x1

    return p0

    :catchall_6f
    move-exception p1

    :try_start_70
    throw p1
    :try_end_71
    .catchall {:try_start_70 .. :try_end_71} :catchall_71

    :catchall_71
    move-exception v0

    invoke-static {p0, p1}, Lkotlin/io/CloseableKt;->closeFinally(Ljava/io/Closeable;Ljava/lang/Throwable;)V

    throw v0

    :cond_76
    return v1
.end method

.method public final screenshot()V
    .registers 5

    .line 1388
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lcom/github/tvbox/osc/player/MyVideoView;->getSurfaceView()Landroid/view/SurfaceView;

    move-result-object v0

    if-nez v0, :cond_35

    .line 1390
    :try_start_8
    sget-object v0, Lkotlin/Result;->Companion:Lkotlin/Result$Companion;

    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lcom/github/tvbox/osc/player/MyVideoView;->doScreenShot()Landroid/graphics/Bitmap;

    move-result-object v0

    invoke-static {v0}, Lkotlin/Result;->constructor-impl(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v0
    :try_end_14
    .catchall {:try_start_8 .. :try_end_14} :catchall_15

    goto :goto_20

    :catchall_15
    move-exception v0

    sget-object v1, Lkotlin/Result;->Companion:Lkotlin/Result$Companion;

    invoke-static {v0}, Lkotlin/ResultKt;->createFailure(Ljava/lang/Throwable;)Ljava/lang/Object;

    move-result-object v0

    invoke-static {v0}, Lkotlin/Result;->constructor-impl(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v0

    :goto_20
    invoke-static {v0}, Lkotlin/Result;->isFailure-impl(Ljava/lang/Object;)Z

    move-result v1

    if-eqz v1, :cond_27

    const/4 v0, 0x0

    :cond_27
    check-cast v0, Landroid/graphics/Bitmap;

    if-nez v0, :cond_31

    .line 1392
    const-string v0, "\u5f53\u524d\u6e32\u67d3\u65b9\u5f0f\u4e0d\u652f\u6301\u622a\u56fe"

    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setMessage(Ljava/lang/String;)V

    return-void

    .line 1395
    :cond_31
    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->saveScreenshot(Landroid/graphics/Bitmap;)V

    return-void

    .line 1398
    :cond_35
    invoke-virtual {v0}, Landroid/view/View;->getWidth()I

    move-result v1

    if-lez v1, :cond_5e

    invoke-virtual {v0}, Landroid/view/View;->getHeight()I

    move-result v1

    if-gtz v1, :cond_42

    goto :goto_5e

    .line 1403
    :cond_42
    invoke-virtual {v0}, Landroid/view/View;->getWidth()I

    move-result v1

    invoke-virtual {v0}, Landroid/view/View;->getHeight()I

    move-result v2

    sget-object v3, Landroid/graphics/Bitmap$Config;->ARGB_8888:Landroid/graphics/Bitmap$Config;

    .line 1402
    invoke-static {v1, v2, v3}, Landroid/graphics/Bitmap;->createBitmap(IILandroid/graphics/Bitmap$Config;)Landroid/graphics/Bitmap;

    move-result-object v1

    .line 1403
    invoke-virtual {v1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    .line 1405
    new-instance v2, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$2b4826853ed45c4d6a91080e2529600f;

    invoke-direct {v2, p0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$2b4826853ed45c4d6a91080e2529600f;-><init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Landroid/graphics/Bitmap;)V

    .line 1412
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->main:Landroid/os/Handler;

    .line 1405
    invoke-static {v0, v1, v2, p0}, Landroid/view/PixelCopy;->request(Landroid/view/SurfaceView;Landroid/graphics/Bitmap;Landroid/view/PixelCopy$OnPixelCopyFinishedListener;Landroid/os/Handler;)V

    return-void

    .line 1399
    :cond_5e
    :goto_5e
    const-string v0, "\u753b\u9762\u8fd8\u6ca1\u51c6\u5907\u597d"

    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setMessage(Ljava/lang/String;)V

    return-void
.end method

.method public final seekPlayerTo(J)V
    .registers 6

    .line 1758
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    if-eqz v0, :cond_c

    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->isLive()Z

    move-result v0

    const/4 v1, 0x1

    if-ne v0, v1, :cond_c

    return-void

    :cond_c
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lxyz/doikki/videoplayer/player/VideoView;->isSeekable()Z

    move-result v0

    if-nez v0, :cond_15

    return-void

    :cond_15
    const/4 v0, 0x2

    const/4 v1, 0x0

    const/4 v2, 0x0

    .line 1760
    invoke-static {p0, v2, v2, v0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->updateWatchTime$default(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;ZZILjava/lang/Object;)V

    .line 1761
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {p0, p1, p2}, Lcom/github/tvbox/osc/player/MyVideoView;->seekTo(J)V

    return-void
.end method

.method public final seekTo(J)V
    .registers 10

    .line 729
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    if-eqz v0, :cond_c

    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->isLive()Z

    move-result v0

    const/4 v1, 0x1

    if-ne v0, v1, :cond_c

    return-void

    :cond_c
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lxyz/doikki/videoplayer/player/VideoView;->isSeekable()Z

    move-result v0

    if-nez v0, :cond_15

    return-void

    .line 731
    :cond_15
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getDuration()J

    move-result-wide v0

    const-wide/16 v2, 0x0

    cmp-long v0, v0, v2

    if-lez v0, :cond_2b

    const-wide/16 v3, 0x0

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getDuration()J

    move-result-wide v5

    move-wide v1, p1

    invoke-static/range {v1 .. v6}, Lkotlin/ranges/RangesKt___RangesKt;->coerceIn(JJJ)J

    move-result-wide p1

    goto :goto_2c

    :cond_2b
    move-wide v1, p1

    .line 732
    :goto_2c
    invoke-virtual {p0, p1, p2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->seekPlayerTo(J)V

    .line 733
    invoke-virtual {p0, p1, p2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setPosition(J)V

    return-void
.end method

.method public final selectDiscChapter(Landroidx/media3/common/MediaChapter;)V
    .registers 6

    invoke-virtual {p1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    .line 1362
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lcom/github/tvbox/osc/player/MyVideoView;->getMediaPlayer()Lxyz/doikki/videoplayer/player/AbstractPlayer;

    move-result-object v0

    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->installedExo(Lxyz/doikki/videoplayer/player/AbstractPlayer;)Lcom/github/tvbox/osc/player/ExoPlayer;

    move-result-object v0

    if-nez v0, :cond_10

    return-void

    :cond_10
    const/4 v1, 0x2

    const/4 v2, 0x0

    const/4 v3, 0x0

    .line 1363
    invoke-static {p0, v3, v3, v1, v2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->updateWatchTime$default(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;ZZILjava/lang/Object;)V

    .line 1364
    invoke-virtual {v0, p1}, Lxyz/doikki/videoplayer/exo/ExoMediaPlayer;->selectDiscChapter(Landroidx/media3/common/MediaChapter;)V

    return-void
.end method

.method public final selectDiscEdition(Landroidx/media3/common/MediaEdition;)V
    .registers 6

    invoke-virtual {p1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    .line 1368
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lcom/github/tvbox/osc/player/MyVideoView;->getMediaPlayer()Lxyz/doikki/videoplayer/player/AbstractPlayer;

    move-result-object v0

    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->installedExo(Lxyz/doikki/videoplayer/player/AbstractPlayer;)Lcom/github/tvbox/osc/player/ExoPlayer;

    move-result-object v0

    if-nez v0, :cond_10

    return-void

    :cond_10
    const/4 v1, 0x2

    const/4 v2, 0x0

    const/4 v3, 0x0

    .line 1369
    invoke-static {p0, v3, v3, v1, v2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->updateWatchTime$default(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;ZZILjava/lang/Object;)V

    .line 1370
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->exoSubtitleView:Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;->clear()V

    .line 1371
    invoke-virtual {v0, p1}, Lxyz/doikki/videoplayer/exo/ExoMediaPlayer;->selectDiscEdition(Landroidx/media3/common/MediaEdition;)V

    return-void
.end method

.method public final selectTrack(Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;Lcom/github/tvbox/osc/player/TrackInfoBean;)V
    .registers 10

    invoke-virtual {p1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    invoke-virtual {p2}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    .line 793
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lcom/github/tvbox/osc/player/MyVideoView;->getMediaPlayer()Lxyz/doikki/videoplayer/player/AbstractPlayer;

    move-result-object v0

    if-nez v0, :cond_f

    return-void

    .line 794
    :cond_f
    const-string v3, "mpv"

    invoke-static {v3}, Lcom/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap;->hasCapability(Ljava/lang/String;)Z

    move-result v3

    if-eqz v3, :mpv_select_start

    instance-of v3, v0, Lcom/koreplay/player/mpv/MpvPlayer;

    if-eqz v3, :mpv_select_start

    sget-object v3, Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;->Subtitle:Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;

    if-ne p1, v3, :mpv_select_start

    return-void

    :mpv_select_start
    iget-object v1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v1}, Lcom/github/tvbox/osc/player/MyVideoView;->getCurrentPosition()J

    move-result-wide v1

    .line 795
    iget-object v3, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    const/4 v4, 0x0

    if-eqz v3, :cond_1f

    invoke-virtual {v3}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getUrl()Ljava/lang/String;

    move-result-object v3

    goto :goto_20

    :cond_1f
    move-object v3, v4

    :goto_20
    if-nez v3, :cond_24

    const-string v3, ""

    :cond_24
    invoke-static {v3}, Lcom/github/tvbox/osc/util/MD5;->string2MD5(Ljava/lang/String;)Ljava/lang/String;

    move-result-object v3

    const/4 v5, 0x2

    const/4 v6, 0x0

    .line 796
    invoke-static {p0, v6, v6, v5, v4}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->updateWatchTime$default(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;ZZILjava/lang/Object;)V

    .line 797
    invoke-virtual {v0}, Lxyz/doikki/videoplayer/player/AbstractPlayer;->pause()V

    .line 799
    const-string v4, "mpv"

    invoke-static {v4}, Lcom/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap;->hasCapability(Ljava/lang/String;)Z

    move-result v4

    if-eqz v4, :mpv_select_legacy

    instance-of v4, v0, Lcom/koreplay/player/mpv/MpvPlayer;

    if-eqz v4, :mpv_select_legacy

    move-object v4, v0

    check-cast v4, Lcom/koreplay/player/mpv/MpvPlayer;

    sget-object v5, Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;->Audio:Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;

    if-ne p1, v5, :mpv_select_video

    const/4 v5, 0x1

    goto :mpv_select_send

    :mpv_select_video
    sget-object v5, Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;->Video:Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;

    if-ne p1, v5, :goto_53

    const/4 v5, 0x2

    :mpv_select_send
    iget v6, p2, Lcom/github/tvbox/osc/player/TrackInfoBean;->trackId:I

    invoke-virtual {v4, v5, v6}, Lcom/koreplay/player/mpv/MpvPlayer;->selectTrack(II)V

    goto :goto_53

    :mpv_select_legacy
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getIjkAvailable()Z

    move-result v4

    if-eqz v4, :cond_43

    instance-of v4, v0, Lcom/github/tvbox/osc/player/IjkMediaPlayer;

    if-eqz v4, :cond_43

    move-object v4, v0

    check-cast v4, Lcom/github/tvbox/osc/player/IjkMediaPlayer;

    iget p2, p2, Lcom/github/tvbox/osc/player/TrackInfoBean;->trackId:I

    invoke-virtual {v4, p2, v3}, Lcom/github/tvbox/osc/player/IjkMediaPlayer;->setTrack(ILjava/lang/String;)V

    goto :goto_53

    .line 800
    :cond_43
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getMedia3Available()Z

    move-result v4

    if-eqz v4, :cond_53

    instance-of v4, v0, Lcom/github/tvbox/osc/player/ExoPlayer;

    if-eqz v4, :cond_53

    move-object v4, v0

    check-cast v4, Lcom/github/tvbox/osc/player/ExoPlayer;

    invoke-virtual {v4, p2, v3}, Lcom/github/tvbox/osc/player/ExoPlayer;->setTrack(Lcom/github/tvbox/osc/player/TrackInfoBean;Ljava/lang/String;)V

    .line 802
    :cond_53
    :goto_53
    sget-object p2, Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;->Subtitle:Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;

    if-ne p1, p2, :cond_5b

    const/4 p1, 0x1

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->showSubtitle(Z)V

    .line 803
    :cond_5b
    iget-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->main:Landroid/os/Handler;

    new-instance p2, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$189c703b895ffca1af674a913f9cde12;

    invoke-direct {p2, p0, v0, v1, v2}, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$189c703b895ffca1af674a913f9cde12;-><init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Lxyz/doikki/videoplayer/player/AbstractPlayer;J)V

    const-wide/16 v0, 0xc8

    invoke-virtual {p1, p2, v0, v1}, Landroid/os/Handler;->postDelayed(Ljava/lang/Runnable;J)Z

    return-void
.end method

.method public final setAudioDecode(I)V
    .registers 2

    .line 180
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->audioDecode$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 111
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableIntState;->setIntValue(I)V

    return-void
.end method

.method public final setAudioOnly(Z)V
    .registers 2

    .line 226
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->audioOnly$delegate:Landroidx/compose/runtime/MutableState;

    invoke-static {p1}, Ljava/lang/Boolean;->valueOf(Z)Ljava/lang/Boolean;

    move-result-object p1

    .line 117
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    return-void
.end method

.method public final setBackgroundPlayback(Ljava/lang/Boolean;)V
    .registers 2

    .line 237
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->backgroundPlayback$delegate:Landroidx/compose/runtime/MutableState;

    .line 117
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    return-void
.end method

.method public final setBoostActive(Z)V
    .registers 2

    .line 249
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->boostActive$delegate:Landroidx/compose/runtime/MutableState;

    invoke-static {p1}, Ljava/lang/Boolean;->valueOf(Z)Ljava/lang/Boolean;

    move-result-object p1

    .line 117
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    return-void
.end method

.method public final setBottomProgress(I)V
    .registers 2

    .line 262
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->bottomProgress$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 111
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableIntState;->setIntValue(I)V

    return-void
.end method

.method public final setBuffered(I)V
    .registers 2

    .line 135
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->buffered$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 111
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableIntState;->setIntValue(I)V

    return-void
.end method

.method public final setCanReparse(Z)V
    .registers 2

    .line 149
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->canReparse$delegate:Landroidx/compose/runtime/MutableState;

    invoke-static {p1}, Ljava/lang/Boolean;->valueOf(Z)Ljava/lang/Boolean;

    move-result-object p1

    .line 117
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    return-void
.end method

.method public final setCurrentLyric(Ljava/lang/String;)V
    .registers 2

    .line 233
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->currentLyric$delegate:Landroidx/compose/runtime/MutableState;

    .line 117
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    return-void
.end method

.method public final setDanmakuAlpha(F)V
    .registers 2

    .line 206
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmakuAlpha$delegate:Landroidx/compose/runtime/MutableFloatState;

    .line 113
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableFloatState;->setFloatValue(F)V

    return-void
.end method

.method public final setDanmakuLines(I)V
    .registers 2

    .line 200
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmakuLines$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 111
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableIntState;->setIntValue(I)V

    return-void
.end method

.method public final setDanmakuOffset(J)V
    .registers 9

    const-wide/32 v2, -0x6ddd00

    const-wide/32 v4, 0x6ddd00

    move-wide v0, p1

    .line 1115
    invoke-static/range {v0 .. v5}, Lkotlin/ranges/RangesKt___RangesKt;->coerceIn(JJJ)J

    move-result-wide p1

    invoke-virtual {p0, p1, p2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setDanmakuOffsetMs(J)V

    .line 1116
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getDanmakuOffsetMs()J

    move-result-wide p1

    invoke-static {p1, p2}, Ljava/lang/Long;->valueOf(J)Ljava/lang/Long;

    move-result-object p1

    const-string p2, "mobile_danmaku_offset"

    invoke-static {p2, p1}, Lcom/orhanobut/hawk/Hawk;->put(Ljava/lang/String;Ljava/lang/Object;)Z

    .line 1117
    iget-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    if-eqz p1, :cond_4d

    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getDanmaku()Ljava/lang/String;

    move-result-object p1

    if-eqz p1, :cond_4d

    .line 1119
    invoke-static {p1}, Lkotlin/text/StringsKt__StringsKt;->isBlank(Ljava/lang/CharSequence;)Z

    move-result p2

    if-nez p2, :cond_4d

    const/4 p2, 0x2

    const/4 v0, 0x0

    const-string v1, "http"

    const/4 v2, 0x0

    invoke-static {p1, v1, v2, p2, v0}, Lkotlin/text/StringsKt__StringsJVMKt;->startsWith$default(Ljava/lang/String;Ljava/lang/String;ZILjava/lang/Object;)Z

    move-result p2

    if-nez p2, :cond_4d

    invoke-static {p1}, Lcom/github/tvbox/osc/player/danmu/DanmuLoadController;->isWsDanmakuUrl(Ljava/lang/String;)Z

    move-result p2

    if-nez p2, :cond_4d

    .line 1120
    iget-object p2, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmuController:Lcom/github/tvbox/osc/player/danmu/DanmuController;

    if-eqz p2, :cond_4d

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->applyDanmakuOffset(Ljava/lang/String;)Ljava/lang/String;

    move-result-object p1

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getTitle()Ljava/lang/String;

    move-result-object v0

    const-string v1, ""

    invoke-interface {p2, p1, v0, v1}, Lcom/github/tvbox/osc/player/danmu/DanmuController;->check(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)V

    .line 1123
    :cond_4d
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getDanmakuOffsetMs()J

    move-result-wide p1

    const-wide/16 v0, 0x0

    cmp-long p1, p1, v0

    if-nez p1, :cond_5a

    const-string p1, "\u5f39\u5e55\u65f6\u5ef6\u5df2\u91cd\u7f6e"

    goto :goto_70

    :cond_5a
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getDanmakuOffsetMs()J

    move-result-wide p1

    invoke-virtual {p0, p1, p2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->formatDanmakuOffset(J)Ljava/lang/String;

    move-result-object p1

    new-instance p2, Ljava/lang/StringBuilder;

    const-string v0, "\u5f39\u5e55\u65f6\u5ef6\uff1a"

    invoke-direct {p2, v0}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {p2, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {p2}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p1

    :goto_70
    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setMessage(Ljava/lang/String;)V

    return-void
.end method

.method public final setDanmakuOffsetMs(J)V
    .registers 3

    .line 1111
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmakuOffsetMs$delegate:Landroidx/compose/runtime/MutableLongState;

    .line 112
    invoke-interface {p0, p1, p2}, Landroidx/compose/runtime/MutableLongState;->setLongValue(J)V

    return-void
.end method

.method public final setDanmakuOn(Z)V
    .registers 2

    .line 172
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmakuOn$delegate:Landroidx/compose/runtime/MutableState;

    invoke-static {p1}, Ljava/lang/Boolean;->valueOf(Z)Ljava/lang/Boolean;

    move-result-object p1

    .line 117
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    return-void
.end method

.method public final setDanmakuScale(F)V
    .registers 2

    .line 202
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmakuScale$delegate:Landroidx/compose/runtime/MutableFloatState;

    .line 113
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableFloatState;->setFloatValue(F)V

    return-void
.end method

.method public final setDanmakuSpeed(F)V
    .registers 2

    .line 204
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmakuSpeed$delegate:Landroidx/compose/runtime/MutableFloatState;

    .line 113
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableFloatState;->setFloatValue(F)V

    return-void
.end method

.method public final setDanmakuStroke(I)V
    .registers 2

    .line 208
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmakuStroke$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 111
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableIntState;->setIntValue(I)V

    return-void
.end method

.method public final setDiscChapters(Ljava/util/List;)V
    .registers 2

    .line 184
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->discChapters$delegate:Landroidx/compose/runtime/MutableState;

    .line 117
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    return-void
.end method

.method public final setDiscEditions(Ljava/util/List;)V
    .registers 2

    .line 186
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->discEditions$delegate:Landroidx/compose/runtime/MutableState;

    .line 117
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    return-void
.end method

.method public final setDolbyVisionOutput(I)V
    .registers 2

    .line 182
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->dolbyVisionOutput$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 111
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableIntState;->setIntValue(I)V

    return-void
.end method

.method public final setDuration(J)V
    .registers 3

    .line 133
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->duration$delegate:Landroidx/compose/runtime/MutableLongState;

    .line 112
    invoke-interface {p0, p1, p2}, Landroidx/compose/runtime/MutableLongState;->setLongValue(J)V

    return-void
.end method

.method public final setEngine(I)V
    .registers 2

    .line 143
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->engine$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 111
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableIntState;->setIntValue(I)V

    return-void
.end method

.method public final setEpisodeTitle(Ljava/lang/String;)V
    .registers 2

    .line 1004
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->episodeTitle$delegate:Landroidx/compose/runtime/MutableState;

    .line 117
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    return-void
.end method

.method public final setFlipY(Z)V
    .registers 2

    .line 223
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->flipY$delegate:Landroidx/compose/runtime/MutableState;

    invoke-static {p1}, Ljava/lang/Boolean;->valueOf(Z)Ljava/lang/Boolean;

    move-result-object p1

    .line 117
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    return-void
.end method

.method public final setHasDanmaku(Z)V
    .registers 2

    .line 170
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->hasDanmaku$delegate:Landroidx/compose/runtime/MutableState;

    invoke-static {p1}, Ljava/lang/Boolean;->valueOf(Z)Ljava/lang/Boolean;

    move-result-object p1

    .line 117
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    return-void
.end method

.method public final setLongPressSpeed(F)V
    .registers 2

    .line 247
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->longPressSpeed$delegate:Landroidx/compose/runtime/MutableFloatState;

    .line 113
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableFloatState;->setFloatValue(F)V

    return-void
.end method

.method public final setMediaPoster(Ljava/lang/String;)V
    .registers 2

    .line 229
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->mediaPoster$delegate:Landroidx/compose/runtime/MutableState;

    .line 117
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    return-void
.end method

.method public final setMessage(Ljava/lang/String;)V
    .registers 2

    .line 154
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->message$delegate:Landroidx/compose/runtime/MutableState;

    .line 117
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    return-void
.end method

.method public final setMirrored(Z)V
    .registers 2

    .line 221
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->mirrored$delegate:Landroidx/compose/runtime/MutableState;

    invoke-static {p1}, Ljava/lang/Boolean;->valueOf(Z)Ljava/lang/Boolean;

    move-result-object p1

    .line 117
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    return-void
.end method

.method public final setNextLyric(Ljava/lang/String;)V
    .registers 2

    .line 235
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->nextLyric$delegate:Landroidx/compose/runtime/MutableState;

    .line 117
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    return-void
.end method

.method public final setOnCompleted(Lkotlin/jvm/functions/Function0;)V
    .registers 2

    .line 269
    iput-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->onCompleted:Lkotlin/jvm/functions/Function0;

    return-void
.end method

.method public final setOnHistoryProgress(Lkotlin/jvm/functions/Function3;)V
    .registers 2

    .line 297
    iput-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->onHistoryProgress:Lkotlin/jvm/functions/Function3;

    return-void
.end method

.method public final setOnRefreshLive(Lkotlin/jvm/functions/Function1;)V
    .registers 2

    .line 272
    iput-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->onRefreshLive:Lkotlin/jvm/functions/Function1;

    return-void
.end method

.method public final setOsd(Ljava/lang/Boolean;Ljava/lang/Boolean;Ljava/lang/Boolean;Ljava/lang/Boolean;)V
    .registers 6

    if-eqz p1, :cond_a

    .line 1655
    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setOsdTime(Ljava/lang/Boolean;)V

    const-string v0, "mobile_osd_time"

    invoke-static {v0, p1}, Lcom/orhanobut/hawk/Hawk;->put(Ljava/lang/String;Ljava/lang/Object;)Z

    :cond_a
    if-eqz p2, :cond_14

    .line 1656
    invoke-virtual {p0, p2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setOsdSpeed(Ljava/lang/Boolean;)V

    const-string p1, "mobile_osd_speed"

    invoke-static {p1, p2}, Lcom/orhanobut/hawk/Hawk;->put(Ljava/lang/String;Ljava/lang/Object;)Z

    :cond_14
    if-eqz p3, :cond_1e

    .line 1657
    invoke-virtual {p0, p3}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setOsdProgress(Ljava/lang/Boolean;)V

    const-string p1, "mobile_osd_progress"

    invoke-static {p1, p3}, Lcom/orhanobut/hawk/Hawk;->put(Ljava/lang/String;Ljava/lang/Object;)Z

    :cond_1e
    if-eqz p4, :cond_28

    .line 1658
    invoke-virtual {p0, p4}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setOsdTitle(Ljava/lang/Boolean;)V

    const-string p0, "mobile_osd_title"

    invoke-static {p0, p4}, Lcom/orhanobut/hawk/Hawk;->put(Ljava/lang/String;Ljava/lang/Object;)Z

    :cond_28
    return-void
.end method

.method public final setOsdFontSize(I)V
    .registers 2

    .line 259
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->osdFontSize$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 111
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableIntState;->setIntValue(I)V

    return-void
.end method

.method public final setOsdProgress(Ljava/lang/Boolean;)V
    .registers 2

    .line 255
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->osdProgress$delegate:Landroidx/compose/runtime/MutableState;

    .line 117
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    return-void
.end method

.method public final setOsdSpeed(Ljava/lang/Boolean;)V
    .registers 2

    .line 253
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->osdSpeed$delegate:Landroidx/compose/runtime/MutableState;

    .line 117
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    return-void
.end method

.method public final setOsdTime(Ljava/lang/Boolean;)V
    .registers 2

    .line 251
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->osdTime$delegate:Landroidx/compose/runtime/MutableState;

    .line 117
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    return-void
.end method

.method public final setOsdTitle(Ljava/lang/Boolean;)V
    .registers 2

    .line 257
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->osdTitle$delegate:Landroidx/compose/runtime/MutableState;

    .line 117
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    return-void
.end method

.method public final setParseFrom(Ljava/lang/String;)V
    .registers 2

    .line 146
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->parseFrom$delegate:Landroidx/compose/runtime/MutableState;

    .line 117
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    return-void
.end method

.method public final setPlayState(I)V
    .registers 2

    .line 137
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->playState$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 111
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableIntState;->setIntValue(I)V

    return-void
.end method

.method public final setPlayToken(I)V
    .registers 2

    .line 452
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->playToken$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 111
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableIntState;->setIntValue(I)V

    return-void
.end method

.method public final setPlaying(Z)V
    .registers 2

    .line 129
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->playing$delegate:Landroidx/compose/runtime/MutableState;

    invoke-static {p1}, Ljava/lang/Boolean;->valueOf(Z)Ljava/lang/Boolean;

    move-result-object p1

    .line 117
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    return-void
.end method

.method public final setPosition(J)V
    .registers 3

    .line 131
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->position$delegate:Landroidx/compose/runtime/MutableLongState;

    .line 112
    invoke-interface {p0, p1, p2}, Landroidx/compose/runtime/MutableLongState;->setLongValue(J)V

    return-void
.end method

.method public final setReparseBusy(Z)V
    .registers 2

    .line 152
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->reparseBusy$delegate:Landroidx/compose/runtime/MutableState;

    invoke-static {p1}, Ljava/lang/Boolean;->valueOf(Z)Ljava/lang/Boolean;

    move-result-object p1

    .line 117
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    return-void
.end method

.method public final setRepeat(Lcom/github/tvbox/osc/mobile/ui/player/RepeatMode;)V
    .registers 2

    .line 245
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->repeat$delegate:Landroidx/compose/runtime/MutableState;

    .line 117
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    return-void
.end method

.method public final setScale(I)V
    .registers 2

    .line 141
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->scale$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 111
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableIntState;->setIntValue(I)V

    return-void
.end method

.method public final setSinger(Ljava/lang/String;)V
    .registers 2

    .line 231
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->singer$delegate:Landroidx/compose/runtime/MutableState;

    .line 117
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    return-void
.end method

.method public final setSkip(II)V
    .registers 10

    const/4 v0, 0x0

    const/16 v1, 0x258

    .line 1623
    invoke-static {p1, v0, v1}, Lkotlin/ranges/RangesKt___RangesKt;->coerceIn(III)I

    move-result p1

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setSkipIntro(I)V

    .line 1624
    invoke-static {p2, v0, v1}, Lkotlin/ranges/RangesKt___RangesKt;->coerceIn(III)I

    move-result p1

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setSkipOutro(I)V

    .line 1625
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getTitle()Ljava/lang/String;

    move-result-object p1

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->skipKey(Ljava/lang/String;)Ljava/lang/String;

    move-result-object p1

    .line 1626
    invoke-static {p1}, Lkotlin/text/StringsKt__StringsKt;->isBlank(Ljava/lang/CharSequence;)Z

    move-result p2

    if-nez p2, :cond_51

    .line 1627
    new-instance p2, Ljava/lang/StringBuilder;

    const-string v1, "mobile_skip_intro_"

    invoke-direct {p2, v1}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {p2, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {p2}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p2

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSkipIntro()I

    move-result v1

    invoke-static {v1}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v1

    invoke-static {p2, v1}, Lcom/orhanobut/hawk/Hawk;->put(Ljava/lang/String;Ljava/lang/Object;)Z

    .line 1628
    new-instance p2, Ljava/lang/StringBuilder;

    const-string v1, "mobile_skip_outro_"

    invoke-direct {p2, v1}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {p2, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {p2}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p1

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSkipOutro()I

    move-result p2

    invoke-static {p2}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object p2

    invoke-static {p1, p2}, Lcom/orhanobut/hawk/Hawk;->put(Ljava/lang/String;Ljava/lang/Object;)Z

    .line 1631
    :cond_51
    iput-boolean v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->introApplied:Z

    .line 1632
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSkipOutro()I

    move-result p1

    if-lez p1, :cond_79

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getDuration()J

    move-result-wide p1

    const-wide/16 v1, 0x0

    cmp-long p1, p1, v1

    if-lez p1, :cond_79

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getPosition()J

    move-result-wide p1

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getDuration()J

    move-result-wide v1

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSkipOutro()I

    move-result v3

    int-to-long v3, v3

    const-wide/16 v5, 0x3e8

    mul-long/2addr v3, v5

    sub-long/2addr v1, v3

    cmp-long p1, p1, v1

    if-ltz p1, :cond_79

    const/4 v0, 0x1

    :cond_79
    iput-boolean v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->outroStopped:Z

    .line 1633
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSkipIntro()I

    move-result p1

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSkipOutro()I

    move-result p2

    new-instance v0, Ljava/lang/StringBuilder;

    const-string v1, "\u5df2\u8bbe\u7f6e\u7247\u5934 "

    invoke-direct {v0, v1}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v0, p1}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    const-string p1, "s / \u7247\u5c3e "

    invoke-virtual {v0, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v0, p2}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    const-string p1, "s"

    invoke-virtual {v0, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p1

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setMessage(Ljava/lang/String;)V

    return-void
.end method

.method public final setSkipIntro(I)V
    .registers 2

    .line 241
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->skipIntro$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 111
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableIntState;->setIntValue(I)V

    return-void
.end method

.method public final setSkipOutro(I)V
    .registers 2

    .line 243
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->skipOutro$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 111
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableIntState;->setIntValue(I)V

    return-void
.end method

.method public final setSleepMinutes(I)V
    .registers 2

    .line 239
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->sleepMinutes$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 111
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableIntState;->setIntValue(I)V

    return-void
.end method

.method public final setSleepTimer(I)V
    .registers 7

    .line 1605
    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setSleepMinutes(I)V

    .line 1606
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->main:Landroid/os/Handler;

    iget-object v1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->sleepTask:Ljava/lang/Runnable;

    invoke-virtual {v0, v1}, Landroid/os/Handler;->removeCallbacks(Ljava/lang/Runnable;)V

    if-lez p1, :cond_1d

    .line 1608
    new-instance v0, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$2984e6c0badc5403256729354f8ef17d;

    invoke-direct {v0, p0}, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$2984e6c0badc5403256729354f8ef17d;-><init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V

    iput-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->sleepTask:Ljava/lang/Runnable;

    .line 1613
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->main:Landroid/os/Handler;

    int-to-long v1, p1

    const-wide/32 v3, 0xea60

    mul-long/2addr v1, v3

    invoke-virtual {p0, v0, v1, v2}, Landroid/os/Handler;->postDelayed(Ljava/lang/Runnable;J)Z

    :cond_1d
    return-void
.end method

.method public final setSpeed(F)V
    .registers 2

    .line 139
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->speed$delegate:Landroidx/compose/runtime/MutableFloatState;

    .line 113
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableFloatState;->setFloatValue(F)V

    return-void
.end method

.method public final setSubtitleColor(I)V
    .registers 2

    .line 196
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleColor$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 111
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableIntState;->setIntValue(I)V

    return-void
.end method

.method public final setSubtitleDelay(J)V
    .registers 3

    .line 176
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleDelay$delegate:Landroidx/compose/runtime/MutableLongState;

    .line 112
    invoke-interface {p0, p1, p2}, Landroidx/compose/runtime/MutableLongState;->setLongValue(J)V

    return-void
.end method

.method public final setSubtitleOffsetPercent(I)V
    .registers 2

    .line 190
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleOffsetPercent$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 111
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableIntState;->setIntValue(I)V

    return-void
.end method

.method public final setSubtitleOn(Z)V
    .registers 2

    .line 174
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleOn$delegate:Landroidx/compose/runtime/MutableState;

    invoke-static {p1}, Ljava/lang/Boolean;->valueOf(Z)Ljava/lang/Boolean;

    move-result-object p1

    .line 117
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    return-void
.end method

.method public final setSubtitleSize(I)V
    .registers 2

    .line 194
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleSize$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 111
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableIntState;->setIntValue(I)V

    return-void
.end method

.method public final setSubtitleStroke(Ljava/lang/Boolean;)V
    .registers 2

    .line 198
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleStroke$delegate:Landroidx/compose/runtime/MutableState;

    .line 117
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    return-void
.end method

.method public final setSubtitleTextSize(I)V
    .registers 3

    const/4 v0, 0x1

    .line 822
    invoke-virtual {p0, p1, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setSubtitleTextSize(IZ)V

    return-void
.end method

.method public final setSubtitleTextSize(IZ)V
    .registers 5

    const/16 v0, 0xc

    const/16 v1, 0x48

    .line 825
    invoke-static {p1, v0, v1}, Lkotlin/ranges/RangesKt___RangesKt;->coerceIn(III)I

    move-result p1

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setSubtitleSize(I)V

    .line 826
    iget-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleView:Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSubtitleSize()I

    move-result v0

    int-to-float v0, v0

    invoke-virtual {p1, v0}, Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;->setTextSize(F)V

    .line 827
    iget-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->exoSubtitleView:Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSubtitleSize()I

    move-result v0

    invoke-virtual {p1, v0}, Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;->setSubtitleSize(I)V

    if-eqz p2, :cond_2d

    .line 828
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSubtitleSize()I

    move-result p0

    invoke-static {p0}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object p0

    const-string p1, "mobile_sub_text_size"

    invoke-static {p1, p0}, Lcom/orhanobut/hawk/Hawk;->put(Ljava/lang/String;Ljava/lang/Object;)Z

    :cond_2d
    return-void
.end method

.method public final setTcpSpeed(J)V
    .registers 3

    .line 219
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->tcpSpeed$delegate:Landroidx/compose/runtime/MutableLongState;

    .line 112
    invoke-interface {p0, p1, p2}, Landroidx/compose/runtime/MutableLongState;->setLongValue(J)V

    return-void
.end method

.method public final setTitle(Ljava/lang/String;)V
    .registers 2

    .line 127
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->title$delegate:Landroidx/compose/runtime/MutableState;

    .line 117
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    return-void
.end method

.method public final setVideoAspect(F)V
    .registers 2

    .line 214
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoAspect$delegate:Landroidx/compose/runtime/MutableFloatState;

    .line 113
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableFloatState;->setFloatValue(F)V

    return-void
.end method

.method public final setVideoDecode(I)V
    .registers 2

    .line 178
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoDecode$delegate:Landroidx/compose/runtime/MutableIntState;

    .line 111
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableIntState;->setIntValue(I)V

    return-void
.end method

.method public final setVideoSizeText(Ljava/lang/String;)V
    .registers 2

    .line 216
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoSizeText$delegate:Landroidx/compose/runtime/MutableState;

    .line 117
    invoke-interface {p0, p1}, Landroidx/compose/runtime/MutableState;->setValue(Ljava/lang/Object;)V

    return-void
.end method

.method public final shiftSubtitle(J)V
    .registers 11

    .line 900
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSubtitleDelay()J

    move-result-wide v0

    add-long v2, v0, p1

    const-wide/16 v4, -0x2710

    const-wide/16 v6, 0x2710

    invoke-static/range {v2 .. v7}, Lkotlin/ranges/RangesKt___RangesKt;->coerceIn(JJJ)J

    move-result-wide p1

    invoke-virtual {p0, p1, p2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setSubtitleDelay(J)V

    .line 901
    iget-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleView:Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSubtitleDelay()J

    move-result-wide v0

    long-to-int p2, v0

    invoke-static {p2}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object p2

    invoke-virtual {p1, p2}, Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;->setSubtitleDelay(Ljava/lang/Integer;)V

    .line 902
    iget-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {p1}, Lcom/github/tvbox/osc/player/MyVideoView;->getMediaPlayer()Lxyz/doikki/videoplayer/player/AbstractPlayer;

    move-result-object p1

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->installedExo(Lxyz/doikki/videoplayer/player/AbstractPlayer;)Lcom/github/tvbox/osc/player/ExoPlayer;

    move-result-object p1

    if-eqz p1, :cond_33

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSubtitleDelay()J

    move-result-wide v0

    long-to-int p0, v0

    invoke-virtual {p1, p0}, Lcom/github/tvbox/osc/player/ExoPlayer;->setInternalSubtitleDelay(I)V

    :cond_33
    return-void
.end method

.method public final shouldCountWatchTime(I)Z
    .registers 4

    .line 1744
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    if-eqz v0, :cond_24

    iget-boolean v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->pauseOnPrepared:Z

    if-nez v0, :cond_24

    const/4 v0, 0x3

    if-eq p1, v0, :cond_e

    const/4 v0, 0x7

    if-ne p1, v0, :cond_24

    .line 1746
    :cond_e
    iget-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {p1}, Lxyz/doikki/videoplayer/player/VideoView;->isPlaying()Z

    move-result p1

    if-eqz p1, :cond_24

    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {p0}, Lxyz/doikki/videoplayer/player/VideoView;->getDuration()J

    move-result-wide p0

    const-wide/16 v0, 0x0

    cmp-long p0, p0, v0

    if-lez p0, :cond_24

    const/4 p0, 0x1

    return p0

    :cond_24
    const/4 p0, 0x0

    return p0
.end method

.method public final showAutoMatchToastOnce(Ljava/lang/String;Ljava/lang/String;)V
    .registers 4

    .line 1218
    invoke-static {p2}, Lkotlin/text/StringsKt__StringsKt;->trim(Ljava/lang/CharSequence;)Ljava/lang/CharSequence;

    move-result-object p2

    invoke-virtual {p2}, Ljava/lang/Object;->toString()Ljava/lang/String;

    move-result-object p2

    .line 1219
    invoke-interface {p2}, Ljava/lang/CharSequence;->length()I

    move-result v0

    if-nez v0, :cond_f

    return-void

    .line 1220
    :cond_f
    new-instance v0, Ljava/lang/StringBuilder;

    invoke-direct {v0}, Ljava/lang/StringBuilder;-><init>()V

    invoke-virtual {v0, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const-string p1, "::"

    invoke-virtual {v0, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v0, p2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p1

    .line 1221
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->lastAutoMatchToastKey:Ljava/lang/String;

    invoke-static {v0, p1}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z

    move-result v0

    if-eqz v0, :cond_2c

    return-void

    .line 1222
    :cond_2c
    iput-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->lastAutoMatchToastKey:Ljava/lang/String;

    .line 1223
    const-string p1, "DanmakuToast"

    invoke-static {p1, p2}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I

    .line 1224
    sget-object p1, Lcom/github/tvbox/osc/mobile/ui/player/DanmakuToast;->INSTANCE:Lcom/github/tvbox/osc/mobile/ui/player/DanmakuToast;

    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->appContext:Landroid/content/Context;

    invoke-virtual {p0}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    invoke-virtual {p1, p0, p2}, Lcom/github/tvbox/osc/mobile/ui/player/DanmakuToast;->show(Landroid/content/Context;Ljava/lang/String;)V

    return-void
.end method

.method public final showLoadedToast(IZ)V
    .registers 5

    if-gtz p1, :cond_3

    return-void

    .line 1233
    :cond_3
    const-string v0, " \u6761\u5f39\u5e55"

    if-eqz p2, :cond_19

    new-instance p2, Ljava/lang/StringBuilder;

    const-string v1, "\u5df2\u81ea\u52a8\u52a0\u8f7d "

    invoke-direct {p2, v1}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    :goto_e
    invoke-virtual {p2, p1}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    invoke-virtual {p2, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {p2}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p1

    goto :goto_21

    :cond_19
    new-instance p2, Ljava/lang/StringBuilder;

    const-string v1, "\u5df2\u52a0\u8f7d "

    invoke-direct {p2, v1}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    goto :goto_e

    .line 1234
    :goto_21
    const-string p2, "DanmakuToast"

    invoke-static {p2, p1}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I

    .line 1235
    sget-object p2, Lcom/github/tvbox/osc/mobile/ui/player/DanmakuToast;->INSTANCE:Lcom/github/tvbox/osc/mobile/ui/player/DanmakuToast;

    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->appContext:Landroid/content/Context;

    invoke-virtual {p0}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    invoke-virtual {p2, p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/DanmakuToast;->show(Landroid/content/Context;Ljava/lang/String;)V

    return-void
.end method

.method public final showSubtitle(Z)V
    .registers 4

    .line 812
    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setSubtitleOn(Z)V

    .line 813
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->updateSubtitleVisibility()V

    if-eqz p1, :cond_37

    .line 814
    iget-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    if-eqz p1, :cond_11

    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getSubtitle()Ljava/lang/String;

    move-result-object p1

    goto :goto_12

    :cond_11
    const/4 p1, 0x0

    :goto_12
    if-eqz p1, :cond_1c

    invoke-static {p1}, Lkotlin/text/StringsKt__StringsKt;->isBlank(Ljava/lang/CharSequence;)Z

    move-result p1

    if-eqz p1, :cond_1b

    goto :goto_1c

    :cond_1b
    return-void

    .line 815
    :cond_1c
    :goto_1c
    sget-object p1, Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;->Subtitle:Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->tracks(Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;)Ljava/util/List;

    move-result-object v0

    .line 816
    invoke-interface {v0}, Ljava/util/Collection;->isEmpty()Z

    move-result v1

    if-nez v1, :cond_37

    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->beanSelected(Ljava/util/List;)Z

    move-result v1

    if-nez v1, :cond_37

    .line 817
    invoke-static {v0}, Lkotlin/collections/CollectionsKt___CollectionsKt;->first(Ljava/util/List;)Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Lcom/github/tvbox/osc/player/TrackInfoBean;

    invoke-virtual {p0, p1, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->selectTrack(Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;Lcom/github/tvbox/osc/player/TrackInfoBean;)V

    :cond_37
    return-void
.end method

.method public final skip(J)V
    .registers 5

    .line 736
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lcom/github/tvbox/osc/player/MyVideoView;->getCurrentPosition()J

    move-result-wide v0

    add-long/2addr v0, p1

    invoke-virtual {p0, v0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->seekTo(J)V

    return-void
.end method

.method public final skipBack()V
    .registers 3

    .line 447
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSeekStepMs()J

    move-result-wide v0

    neg-long v0, v0

    invoke-virtual {p0, v0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->skip(J)V

    return-void
.end method

.method public final skipForward()V
    .registers 3

    .line 449
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSeekStepMs()J

    move-result-wide v0

    invoke-virtual {p0, v0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->skip(J)V

    return-void
.end method

.method public final skipKey(Ljava/lang/String;)Ljava/lang/String;
    .registers 5

    const/4 v0, 0x2

    .line 1619
    const-string v1, " \u00b7 "

    const/4 v2, 0x0

    invoke-static {p1, v1, v2, v0, v2}, Lkotlin/text/StringsKt__StringsKt;->substringBefore$default(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;ILjava/lang/Object;)Ljava/lang/String;

    move-result-object p1

    invoke-static {p1}, Lkotlin/text/StringsKt__StringsKt;->trim(Ljava/lang/CharSequence;)Ljava/lang/CharSequence;

    move-result-object p1

    invoke-virtual {p1}, Ljava/lang/Object;->toString()Ljava/lang/String;

    move-result-object p1

    invoke-static {p1}, Lkotlin/text/StringsKt__StringsKt;->isBlank(Ljava/lang/CharSequence;)Z

    move-result v0

    if-eqz v0, :cond_24

    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    if-eqz p0, :cond_1e

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getUrl()Ljava/lang/String;

    move-result-object v2

    :cond_1e
    if-nez v2, :cond_23

    const-string p0, ""

    return-object p0

    :cond_23
    return-object v2

    :cond_24
    return-object p1
.end method

.method public final stopForSwitch()V
    .registers 4

    .line 1247
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->main:Landroid/os/Handler;

    iget-object v1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->errorWatchdog:Ljava/lang/Runnable;

    invoke-virtual {v0, v1}, Landroid/os/Handler;->removeCallbacks(Ljava/lang/Runnable;)V

    const/4 v0, 0x0

    .line 1248
    iput-boolean v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->liveRecoveryAttempted:Z

    const/4 v1, 0x0

    .line 1249
    iput-object v1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->pendingLiveRefresh:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    .line 1250
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->clearSubtitleOutput()V

    .line 1251
    invoke-static {}, Lkotlin/collections/CollectionsKt__CollectionsKt;->emptyList()Ljava/util/List;

    move-result-object v1

    invoke-virtual {p0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setDiscChapters(Ljava/util/List;)V

    .line 1252
    invoke-static {}, Lkotlin/collections/CollectionsKt__CollectionsKt;->emptyList()Ljava/util/List;

    move-result-object v1

    invoke-virtual {p0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setDiscEditions(Ljava/util/List;)V

    .line 1253
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->releasePlayer()V

    .line 1254
    iget-object v1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->wsDanmaku:Lcom/github/tvbox/osc/mobile/ui/player/WsDanmakuService;

    if-eqz v1, :cond_28

    invoke-virtual {v1}, Lcom/github/tvbox/osc/mobile/ui/player/WsDanmakuService;->close()V

    .line 1255
    :cond_28
    iget-object v1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmuController:Lcom/github/tvbox/osc/player/danmu/DanmuController;

    if-eqz v1, :cond_2f

    invoke-interface {v1}, Lcom/github/tvbox/osc/player/danmu/DanmuController;->reset()V

    .line 1256
    :cond_2f
    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setHasDanmaku(Z)V

    const-wide/16 v1, 0x0

    .line 1257
    invoke-virtual {p0, v1, v2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setPosition(J)V

    .line 1258
    invoke-virtual {p0, v1, v2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setDuration(J)V

    .line 1259
    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setBuffered(I)V

    .line 1260
    invoke-virtual {p0, v1, v2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setTcpSpeed(J)V

    return-void
.end method

.method public final syncProgress()V
    .registers 13

    .line 1770
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lcom/github/tvbox/osc/player/MyVideoView;->getMediaPlayer()Lxyz/doikki/videoplayer/player/AbstractPlayer;

    move-result-object v0

    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->installedExo(Lxyz/doikki/videoplayer/player/AbstractPlayer;)Lcom/github/tvbox/osc/player/ExoPlayer;

    move-result-object v0

    const/4 v1, 0x0

    if-eqz v0, :cond_12

    .line 1771
    invoke-virtual {v0}, Lxyz/doikki/videoplayer/exo/ExoMediaPlayer;->getDiscChapters()Ljava/util/List;

    move-result-object v2

    goto :goto_13

    :cond_12
    move-object v2, v1

    :goto_13
    if-nez v2, :cond_19

    invoke-static {}, Lkotlin/collections/CollectionsKt__CollectionsKt;->emptyList()Ljava/util/List;

    move-result-object v2

    :cond_19
    invoke-virtual {p0, v2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setDiscChapters(Ljava/util/List;)V

    if-eqz v0, :cond_22

    .line 1772
    invoke-virtual {v0}, Lxyz/doikki/videoplayer/exo/ExoMediaPlayer;->getDiscEditions()Ljava/util/List;

    move-result-object v1

    :cond_22
    if-nez v1, :cond_28

    invoke-static {}, Lkotlin/collections/CollectionsKt__CollectionsKt;->emptyList()Ljava/util/List;

    move-result-object v1

    :cond_28
    invoke-virtual {p0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setDiscEditions(Ljava/util/List;)V

    .line 1773
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->syncVideoSize()V

    .line 1774
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lxyz/doikki/videoplayer/player/VideoView;->getTcpSpeed()J

    move-result-wide v0

    const-wide/16 v2, 0x0

    invoke-static {v0, v1, v2, v3}, Lkotlin/ranges/RangesKt___RangesKt;->coerceAtLeast(JJ)J

    move-result-wide v0

    invoke-virtual {p0, v0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setTcpSpeed(J)V

    .line 1775
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lxyz/doikki/videoplayer/player/VideoView;->getDuration()J

    move-result-wide v0

    invoke-static {v0, v1, v2, v3}, Lkotlin/ranges/RangesKt___RangesKt;->coerceAtLeast(JJ)J

    move-result-wide v0

    invoke-virtual {p0, v0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setDuration(J)V

    .line 1776
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lcom/github/tvbox/osc/player/MyVideoView;->getCurrentPosition()J

    move-result-wide v0

    invoke-static {v0, v1, v2, v3}, Lkotlin/ranges/RangesKt___RangesKt;->coerceAtLeast(JJ)J

    move-result-wide v0

    invoke-virtual {p0, v0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setPosition(J)V

    .line 1777
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getPosition()J

    move-result-wide v0

    invoke-virtual {p0, v0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->updateCurrentLyric(J)V

    .line 1779
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    const-wide/16 v4, 0x3e8

    const/4 v1, 0x1

    if-eqz v0, :cond_6c

    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->isLive()Z

    move-result v0

    if-ne v0, v1, :cond_6c

    goto :goto_a7

    :cond_6c
    iget-boolean v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->introApplied:Z

    if-nez v0, :cond_a7

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSkipIntro()I

    move-result v0

    if-lez v0, :cond_a7

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getDuration()J

    move-result-wide v6

    cmp-long v0, v6, v2

    if-lez v0, :cond_a7

    .line 1780
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getPosition()J

    move-result-wide v6

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSkipIntro()I

    move-result v0

    int-to-long v8, v0

    mul-long/2addr v8, v4

    const-wide/16 v10, 0x1f4

    add-long/2addr v8, v10

    cmp-long v0, v6, v8

    if-ltz v0, :cond_92

    .line 1781
    iput-boolean v1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->introApplied:Z

    goto :goto_a7

    .line 1782
    :cond_92
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getPosition()J

    move-result-wide v6

    const-wide/16 v8, 0x12c

    cmp-long v0, v6, v8

    if-lez v0, :cond_a7

    .line 1783
    iput-boolean v1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->introApplied:Z

    .line 1784
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSkipIntro()I

    move-result v0

    int-to-long v6, v0

    mul-long/2addr v6, v4

    invoke-virtual {p0, v6, v7}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->seekPlayerTo(J)V

    .line 1788
    :cond_a7
    :goto_a7
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    if-eqz v0, :cond_b2

    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->isLive()Z

    move-result v0

    if-ne v0, v1, :cond_b2

    goto :goto_f2

    :cond_b2
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSkipOutro()I

    move-result v0

    if-lez v0, :cond_f2

    iget-boolean v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->outroStopped:Z

    if-nez v0, :cond_f2

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getDuration()J

    move-result-wide v6

    cmp-long v0, v6, v2

    if-lez v0, :cond_f2

    .line 1789
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getPosition()J

    move-result-wide v2

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getDuration()J

    move-result-wide v6

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSkipOutro()I

    move-result v0

    int-to-long v8, v0

    mul-long/2addr v8, v4

    sub-long/2addr v6, v8

    cmp-long v0, v2, v6

    if-ltz v0, :cond_f2

    .line 1791
    iput-boolean v1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->outroStopped:Z

    .line 1792
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lcom/github/tvbox/osc/player/MyVideoView;->pause()V

    .line 1793
    const-string v0, "\u5df2\u5230\u7247\u5c3e"

    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setMessage(Ljava/lang/String;)V

    .line 1794
    sget-object v0, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->INSTANCE:Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;

    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->getAutoNext()Z

    move-result v0

    if-eqz v0, :cond_f2

    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->onCompleted:Lkotlin/jvm/functions/Function0;

    if-eqz v0, :cond_f2

    invoke-interface {v0}, Lkotlin/jvm/functions/Function0;->invoke()Ljava/lang/Object;

    .line 1796
    :cond_f2
    :goto_f2
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lxyz/doikki/videoplayer/player/VideoView;->getBufferedPercentage()I

    move-result v0

    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setBuffered(I)V

    .line 1797
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lxyz/doikki/videoplayer/player/VideoView;->isPlaying()Z

    move-result v0

    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setPlaying(Z)V

    return-void
.end method

.method public final syncVideoSize()V
    .registers 7

    .line 1375
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lcom/github/tvbox/osc/player/MyVideoView;->getVideoSize()[I

    move-result-object v0

    if-eqz v0, :cond_47

    .line 1376
    array-length v1, v0

    const/4 v2, 0x2

    if-lt v1, v2, :cond_47

    const/4 v1, 0x1

    aget v2, v0, v1

    if-lez v2, :cond_47

    const/4 v3, 0x0

    .line 1377
    aget v4, v0, v3

    int-to-float v4, v4

    int-to-float v2, v2

    div-float/2addr v4, v2

    const/4 v2, 0x0

    cmpl-float v2, v4, v2

    if-lez v2, :cond_47

    .line 1379
    invoke-virtual {p0, v4}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setVideoAspect(F)V

    .line 1380
    aget v2, v0, v3

    aget v4, v0, v1

    new-instance v5, Ljava/lang/StringBuilder;

    invoke-direct {v5}, Ljava/lang/StringBuilder;-><init>()V

    invoke-virtual {v5, v2}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    const-string v2, "\u00d7"

    invoke-virtual {v5, v2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v5, v4}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    invoke-virtual {v5}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v2

    invoke-virtual {p0, v2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setVideoSizeText(Ljava/lang/String;)V

    .line 1381
    iget-object v2, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->exoSubtitleView:Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;

    aget v3, v0, v3

    aget v0, v0, v1

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getScale()I

    move-result p0

    invoke-virtual {v2, v3, v0, p0}, Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;->setVideoGeometry(III)V

    :cond_47
    return-void
.end method

.method public final toast(Ljava/lang/String;)V
    .registers 4

    .line 1555
    invoke-static {p1}, Lkotlin/text/StringsKt__StringsKt;->isBlank(Ljava/lang/CharSequence;)Z

    move-result v0

    if-eqz v0, :cond_7

    return-void

    .line 1556
    :cond_7
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->main:Landroid/os/Handler;

    new-instance v1, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$230ad5185439873cdaae534e9eff15be;

    invoke-direct {v1, p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$230ad5185439873cdaae534e9eff15be;-><init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Ljava/lang/String;)V

    invoke-virtual {v0, v1}, Landroid/os/Handler;->post(Ljava/lang/Runnable;)Z

    return-void
.end method

.method public final toggleAudioOnly()V
    .registers 2

    .line 1467
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getAudioOnly()Z

    move-result v0

    xor-int/lit8 v0, v0, 0x1

    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setAudioOnly(Z)V

    .line 1468
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->applyAudioOnlyView()V

    return-void
.end method

.method public final toggleBackgroundPlayback()V
    .registers 2

    .line 719
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getBackgroundPlayback()Ljava/lang/Boolean;

    move-result-object v0

    invoke-virtual {v0}, Ljava/lang/Boolean;->booleanValue()Z

    move-result v0

    xor-int/lit8 v0, v0, 0x1

    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->updateBackgroundPlayback(Z)V

    return-void
.end method

.method public final toggleDanmaku()Z
    .registers 2

    .line 997
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->danmuController:Lcom/github/tvbox/osc/player/danmu/DanmuController;

    if-eqz v0, :cond_9

    invoke-interface {v0}, Lcom/github/tvbox/osc/player/danmu/DanmuController;->toggle()Z

    move-result v0

    goto :goto_12

    :cond_9
    invoke-static {}, Lcom/github/tvbox/osc/util/DanmuHelper;->isOpen()Z

    move-result v0

    if-nez v0, :cond_11

    const/4 v0, 0x1

    goto :goto_12

    :cond_11
    const/4 v0, 0x0

    .line 998
    :goto_12
    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setDanmakuOn(Z)V

    .line 999
    invoke-static {v0}, Lcom/github/tvbox/osc/util/DanmuHelper;->setOpen(Z)V

    return v0
.end method

.method public final toggleFlipY()V
    .registers 2

    .line 1453
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getFlipY()Z

    move-result v0

    xor-int/lit8 v0, v0, 0x1

    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setFlipY(Z)V

    .line 1454
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->applyFlip()V

    return-void
.end method

.method public final toggleMirror()V
    .registers 2

    .line 1447
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getMirrored()Z

    move-result v0

    xor-int/lit8 v0, v0, 0x1

    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setMirrored(Z)V

    .line 1448
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->applyFlip()V

    return-void
.end method

.method public final togglePlay()V
    .registers 3

    const/4 v0, 0x0

    .line 686
    iput-boolean v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->pauseOnPrepared:Z

    .line 687
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getMuted()Z

    move-result v1

    invoke-virtual {v0, v1}, Lxyz/doikki/videoplayer/player/VideoView;->setMute(Z)V

    .line 688
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lxyz/doikki/videoplayer/player/VideoView;->isPlaying()Z

    move-result v0

    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    if-eqz v0, :cond_1a

    invoke-virtual {p0}, Lcom/github/tvbox/osc/player/MyVideoView;->pause()V

    return-void

    :cond_1a
    invoke-virtual {p0}, Lcom/github/tvbox/osc/player/MyVideoView;->start()V

    return-void
.end method

.method public final toggleSubtitleStroke()V
    .registers 4

    .line 872
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSubtitleStroke()Ljava/lang/Boolean;

    move-result-object v0

    invoke-virtual {v0}, Ljava/lang/Boolean;->booleanValue()Z

    move-result v0

    xor-int/lit8 v0, v0, 0x1

    invoke-static {v0}, Ljava/lang/Boolean;->valueOf(Z)Ljava/lang/Boolean;

    move-result-object v0

    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setSubtitleStroke(Ljava/lang/Boolean;)V

    .line 873
    const-string v0, "mobile_sub_stroke"

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSubtitleStroke()Ljava/lang/Boolean;

    move-result-object v1

    invoke-static {v0, v1}, Lcom/orhanobut/hawk/Hawk;->put(Ljava/lang/String;Ljava/lang/Object;)Z

    .line 874
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->exoSubtitleView:Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;

    iget v1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleColorValue:I

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSubtitleStroke()Ljava/lang/Boolean;

    move-result-object v2

    invoke-virtual {v2}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    invoke-virtual {v2}, Ljava/lang/Boolean;->booleanValue()Z

    move-result v2

    invoke-virtual {v0, v1, v2}, Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;->setSubtitleStyle(IZ)V

    .line 875
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSubtitleStroke()Ljava/lang/Boolean;

    move-result-object v0

    invoke-virtual {v0}, Ljava/lang/Boolean;->booleanValue()Z

    move-result v0

    .line 878
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleView:Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;

    const/4 v1, 0x0

    if-eqz v0, :cond_41

    const/high16 v0, 0x40400000    # 3.0f

    const/high16 v2, -0x1000000

    .line 876
    invoke-virtual {p0, v0, v1, v1, v2}, Landroid/widget/TextView;->setShadowLayer(FFFI)V

    return-void

    :cond_41
    const/4 v0, 0x0

    .line 878
    invoke-virtual {p0, v1, v1, v1, v0}, Landroid/widget/TextView;->setShadowLayer(FFFI)V

    return-void
.end method

.method public final tracks(Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;)Ljava/util/List;
    .registers 5

    invoke-virtual {p1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->mpvTracksRevision$delegate:Landroidx/compose/runtime/MutableIntState;

    invoke-interface {v0}, Landroidx/compose/runtime/IntState;->getIntValue()I

    move-result v0

    .line 778
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lcom/github/tvbox/osc/player/MyVideoView;->getMediaPlayer()Lxyz/doikki/videoplayer/player/AbstractPlayer;

    move-result-object v0

    if-nez v0, :cond_10

    invoke-static {}, Lkotlin/collections/CollectionsKt__CollectionsKt;->emptyList()Ljava/util/List;

    move-result-object p0

    return-object p0

    .line 780
    :cond_10
    const/4 v2, 0x0

    const-string v1, "mpv"

    invoke-static {v1}, Lcom/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap;->hasCapability(Ljava/lang/String;)Z

    move-result v1

    if-eqz v1, :mpv_tracks_legacy

    instance-of v1, v0, Lcom/koreplay/player/mpv/MpvPlayer;

    if-eqz v1, :mpv_tracks_legacy

    sget-object v1, Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;->Subtitle:Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;

    if-eq p1, v1, :mpv_tracks_subtitle

    check-cast v0, Lcom/koreplay/player/mpv/MpvPlayer;

    invoke-virtual {v0}, Lcom/koreplay/player/mpv/MpvPlayer;->getTrackInfo()Lcom/github/tvbox/osc/player/TrackInfo;

    move-result-object p0

    goto :goto_34

    :mpv_tracks_subtitle
    invoke-static {}, Lkotlin/collections/CollectionsKt__CollectionsKt;->emptyList()Ljava/util/List;

    move-result-object p0

    return-object p0

    :mpv_tracks_legacy
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getIjkAvailable()Z

    move-result v1

    const/4 v2, 0x0

    if-eqz v1, :cond_22

    instance-of v1, v0, Lcom/github/tvbox/osc/player/IjkMediaPlayer;

    if-eqz v1, :cond_22

    check-cast v0, Lcom/github/tvbox/osc/player/IjkMediaPlayer;

    invoke-virtual {v0}, Lcom/github/tvbox/osc/player/IjkMediaPlayer;->getTrackInfo()Lcom/github/tvbox/osc/player/TrackInfo;

    move-result-object p0

    goto :goto_34

    .line 781
    :cond_22
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getMedia3Available()Z

    move-result p0

    if-eqz p0, :cond_33

    instance-of p0, v0, Lcom/github/tvbox/osc/player/ExoPlayer;

    if-eqz p0, :cond_33

    check-cast v0, Lcom/github/tvbox/osc/player/ExoPlayer;

    invoke-virtual {v0}, Lcom/github/tvbox/osc/player/ExoPlayer;->getTrackInfo()Lcom/github/tvbox/osc/player/TrackInfo;

    move-result-object p0

    goto :goto_34

    :cond_33
    move-object p0, v2

    :goto_34
    if-nez p0, :cond_3b

    .line 783
    invoke-static {}, Lkotlin/collections/CollectionsKt__CollectionsKt;->emptyList()Ljava/util/List;

    move-result-object p0

    return-object p0

    .line 784
    :cond_3b
    sget-object v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$WhenMappings;->$EnumSwitchMapping$0:[I

    invoke-virtual {p1}, Ljava/lang/Enum;->ordinal()I

    move-result p1

    aget p1, v0, p1

    const/4 v0, 0x1

    if-eq p1, v0, :cond_60

    const/4 v0, 0x2

    if-eq p1, v0, :cond_58

    const/4 v0, 0x3

    if-ne p1, v0, :cond_54

    .line 787
    invoke-virtual {p0}, Lcom/github/tvbox/osc/player/TrackInfo;->getSubtitle()Ljava/util/List;

    move-result-object p0

    invoke-virtual {p0}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    return-object p0

    .line 784
    :cond_54
    invoke-static {}, Lcoil3/decode/$$ExternalSynthetic$kp$0d87bc35dd6ce3ec719220cc7fd64673;->m()V

    return-object v2

    .line 786
    :cond_58
    invoke-virtual {p0}, Lcom/github/tvbox/osc/player/TrackInfo;->getVideo()Ljava/util/List;

    move-result-object p0

    invoke-virtual {p0}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    return-object p0

    .line 785
    :cond_60
    invoke-virtual {p0}, Lcom/github/tvbox/osc/player/TrackInfo;->getAudio()Ljava/util/List;

    move-result-object p0

    invoke-virtual {p0}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    return-object p0
.end method

.method public final updateAudioDecode(I)V
    .registers 3

    .line 1347
    sget-object v0, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->INSTANCE:Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;

    invoke-virtual {v0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->setAudioDecode(I)V

    .line 1348
    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->getAudioDecode()I

    move-result p1

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setAudioDecode(I)V

    .line 1349
    iget-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {p1}, Lcom/github/tvbox/osc/player/MyVideoView;->getMediaPlayer()Lxyz/doikki/videoplayer/player/AbstractPlayer;

    move-result-object p1

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->installedExo(Lxyz/doikki/videoplayer/player/AbstractPlayer;)Lcom/github/tvbox/osc/player/ExoPlayer;

    move-result-object p1

    if-eqz p1, :cond_23

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getAudioDecode()I

    move-result v0

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getVideoDecode()I

    move-result p0

    invoke-virtual {p1, v0, p0}, Lxyz/doikki/videoplayer/exo/ExoMediaPlayer;->setDecodeModes(II)V

    :cond_23
    return-void
.end method

.method public final updateBackgroundPlayback(Z)V
    .registers 4

    .line 723
    invoke-static {p1}, Ljava/lang/Boolean;->valueOf(Z)Ljava/lang/Boolean;

    move-result-object v0

    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setBackgroundPlayback(Ljava/lang/Boolean;)V

    .line 724
    const-string v0, "mobile_bg_play"

    invoke-static {p1}, Ljava/lang/Boolean;->valueOf(Z)Ljava/lang/Boolean;

    move-result-object v1

    invoke-static {v0, v1}, Lcom/orhanobut/hawk/Hawk;->put(Ljava/lang/String;Ljava/lang/Object;)Z

    if-nez p1, :cond_1c

    .line 725
    sget-object p1, Lcom/github/tvbox/osc/mobile/ui/player/BackgroundPlaybackService;->Companion:Lcom/github/tvbox/osc/mobile/ui/player/BackgroundPlaybackService$Companion;

    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->appContext:Landroid/content/Context;

    invoke-virtual {v0}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    invoke-virtual {p1, v0, p0}, Lcom/github/tvbox/osc/mobile/ui/player/BackgroundPlaybackService$Companion;->disable(Landroid/content/Context;Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V

    :cond_1c
    return-void
.end method

.method public final updateBottomProgress(I)V
    .registers 4

    const/4 v0, 0x0

    const/4 v1, 0x2

    .line 1667
    invoke-static {p1, v0, v1}, Lkotlin/ranges/RangesKt___RangesKt;->coerceIn(III)I

    move-result p1

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setBottomProgress(I)V

    .line 1668
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getBottomProgress()I

    move-result p0

    invoke-static {p0}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object p0

    const-string p1, "mobile_btm_progress"

    invoke-static {p1, p0}, Lcom/orhanobut/hawk/Hawk;->put(Ljava/lang/String;Ljava/lang/Object;)Z

    return-void
.end method

.method public final updateCurrentLyric(J)V
    .registers 7

    .line 1504
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->lyricLines:Ljava/util/List;

    invoke-interface {v0}, Ljava/util/List;->isEmpty()Z

    move-result v0

    const-string v1, ""

    if-eqz v0, :cond_25

    .line 1505
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getCurrentLyric()Ljava/lang/String;

    move-result-object p1

    invoke-interface {p1}, Ljava/lang/CharSequence;->length()I

    move-result p1

    if-lez p1, :cond_17

    invoke-virtual {p0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setCurrentLyric(Ljava/lang/String;)V

    .line 1506
    :cond_17
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getNextLyric()Ljava/lang/String;

    move-result-object p1

    invoke-interface {p1}, Ljava/lang/CharSequence;->length()I

    move-result p1

    if-lez p1, :cond_24

    invoke-virtual {p0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setNextLyric(Ljava/lang/String;)V

    :cond_24
    return-void

    .line 1509
    :cond_25
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->lyricLines:Ljava/util/List;

    .line 391
    invoke-interface {v0}, Ljava/util/List;->size()I

    move-result v2

    invoke-interface {v0, v2}, Ljava/util/List;->listIterator(I)Ljava/util/ListIterator;

    move-result-object v0

    .line 392
    :cond_2f
    invoke-interface {v0}, Ljava/util/ListIterator;->hasPrevious()Z

    move-result v2

    if-eqz v2, :cond_48

    .line 393
    invoke-interface {v0}, Ljava/util/ListIterator;->previous()Ljava/lang/Object;

    move-result-object v2

    check-cast v2, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$LyricLine;

    .line 1509
    invoke-virtual {v2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$LyricLine;->getAt()J

    move-result-wide v2

    cmp-long v2, v2, p1

    if-gtz v2, :cond_2f

    .line 394
    invoke-interface {v0}, Ljava/util/ListIterator;->nextIndex()I

    move-result p1

    goto :goto_49

    :cond_48
    const/4 p1, -0x1

    .line 1510
    :goto_49
    iget-object p2, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->lyricLines:Ljava/util/List;

    invoke-static {p2, p1}, Lkotlin/collections/CollectionsKt___CollectionsKt;->getOrNull(Ljava/util/List;I)Ljava/lang/Object;

    move-result-object p2

    check-cast p2, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$LyricLine;

    const/4 v0, 0x0

    if-eqz p2, :cond_59

    invoke-virtual {p2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$LyricLine;->getText()Ljava/lang/String;

    move-result-object p2

    goto :goto_5a

    :cond_59
    move-object p2, v0

    :goto_5a
    if-nez p2, :cond_5d

    move-object p2, v1

    .line 1511
    :cond_5d
    iget-object v2, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->lyricLines:Ljava/util/List;

    add-int/lit8 p1, p1, 0x1

    invoke-static {v2, p1}, Lkotlin/collections/CollectionsKt___CollectionsKt;->getOrNull(Ljava/util/List;I)Ljava/lang/Object;

    move-result-object p1

    check-cast p1, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$LyricLine;

    if-eqz p1, :cond_6d

    invoke-virtual {p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$LyricLine;->getText()Ljava/lang/String;

    move-result-object v0

    :cond_6d
    if-nez v0, :cond_70

    goto :goto_71

    :cond_70
    move-object v1, v0

    .line 1512
    :goto_71
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getCurrentLyric()Ljava/lang/String;

    move-result-object p1

    invoke-static {p2, p1}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z

    move-result p1

    if-nez p1, :cond_7e

    invoke-virtual {p0, p2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setCurrentLyric(Ljava/lang/String;)V

    .line 1513
    :cond_7e
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getNextLyric()Ljava/lang/String;

    move-result-object p1

    invoke-static {v1, p1}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z

    move-result p1

    if-nez p1, :cond_8b

    invoke-virtual {p0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setNextLyric(Ljava/lang/String;)V

    :cond_8b
    return-void
.end method

.method public final updateDolbyVisionOutput(I)V
    .registers 24

    move-object/from16 v0, p0

    .line 1353
    sget-object v1, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->INSTANCE:Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;

    move/from16 v2, p1

    invoke-virtual {v1, v2}, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->setDolbyVisionOutput(I)V

    .line 1354
    invoke-virtual {v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->getDolbyVisionOutput()I

    move-result v1

    invoke-virtual {v0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setDolbyVisionOutput(I)V

    .line 1355
    iget-object v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    if-nez v2, :cond_15

    return-void

    .line 1356
    :cond_15
    iget-object v1, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v1}, Lcom/github/tvbox/osc/player/MyVideoView;->getCurrentPosition()J

    move-result-wide v13

    iget-object v1, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v1}, Lxyz/doikki/videoplayer/player/VideoView;->isPlaying()Z

    move-result v12

    const v20, 0xf9ff

    const/16 v21, 0x0

    const/4 v3, 0x0

    const/4 v4, 0x0

    const/4 v5, 0x0

    const/4 v6, 0x0

    const/4 v7, 0x0

    const/4 v8, 0x0

    const/4 v9, 0x0

    const/4 v10, 0x0

    const/4 v11, 0x0

    const/4 v15, 0x0

    const/16 v16, 0x0

    const/16 v17, 0x0

    const/16 v18, 0x0

    const/16 v19, 0x0

    invoke-static/range {v2 .. v21}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->copy$default(Lcom/github/tvbox/osc/mobile/data/PlayRequest;Ljava/lang/String;Ljava/lang/String;Ljava/util/Map;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;ZZJILjava/lang/String;Lcom/github/tvbox/osc/mobile/data/PlayOrigin;ZLjava/lang/String;ILjava/lang/Object;)Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    move-result-object v1

    invoke-virtual {v0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->play(Lcom/github/tvbox/osc/mobile/data/PlayRequest;)V

    .line 1358
    iget-object v1, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    const-wide/16 v2, 0x0

    if-eqz v1, :cond_4d

    invoke-virtual {v1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getStartPositionMs()J

    move-result-wide v4

    invoke-static {v4, v5, v2, v3}, Lkotlin/ranges/RangesKt___RangesKt;->coerceAtLeast(JJ)J

    move-result-wide v2

    :cond_4d
    iput-wide v2, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->resumePosition:J

    return-void
.end method

.method public final updateEngine(I)V
    .registers 25

    move-object/from16 v0, p0

    .line 761
    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getEngine()I

    move-result v1

    move/from16 v2, p1

    if-ne v2, v1, :cond_b

    goto :goto_31

    .line 762
    :cond_b
    invoke-virtual/range {p0 .. p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setEngine(I)V

    .line 763
    const-string v1, "play_type"

    invoke-static {v2}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v2

    invoke-static {v1, v2}, Lcom/orhanobut/hawk/Hawk;->put(Ljava/lang/String;Ljava/lang/Object;)Z

    .line 764
    iget-object v3, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    if-nez v3, :cond_1c

    goto :goto_31

    .line 765
    :cond_1c
    iget-object v1, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v1}, Lcom/github/tvbox/osc/player/MyVideoView;->getCurrentPosition()J

    move-result-wide v1

    const-wide/16 v4, 0x0

    invoke-static {v1, v2, v4, v5}, Lkotlin/ranges/RangesKt___RangesKt;->coerceAtLeast(JJ)J

    move-result-wide v1

    const/4 v6, 0x0

    .line 766
    iput-boolean v6, v0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->liveRecoveryAttempted:Z

    .line 767
    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->refreshLivePlayback()Z

    move-result v6

    if-eqz v6, :cond_32

    :goto_31
    return-void

    .line 768
    :cond_32
    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->releasePlayer()V

    .line 769
    invoke-virtual {v3}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->isLive()Z

    move-result v6

    if-eqz v6, :cond_3d

    move-wide v14, v4

    goto :goto_3e

    :cond_3d
    move-wide v14, v1

    :goto_3e
    const v21, 0xfbff

    const/16 v22, 0x0

    const/4 v4, 0x0

    const/4 v5, 0x0

    const/4 v6, 0x0

    const/4 v7, 0x0

    const/4 v8, 0x0

    const/4 v9, 0x0

    const/4 v10, 0x0

    const/4 v11, 0x0

    const/4 v12, 0x0

    const/4 v13, 0x0

    const/16 v16, 0x0

    const/16 v17, 0x0

    const/16 v18, 0x0

    const/16 v19, 0x0

    const/16 v20, 0x0

    invoke-static/range {v3 .. v22}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->copy$default(Lcom/github/tvbox/osc/mobile/data/PlayRequest;Ljava/lang/String;Ljava/lang/String;Ljava/util/Map;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;ZZJILjava/lang/String;Lcom/github/tvbox/osc/mobile/data/PlayOrigin;ZLjava/lang/String;ILjava/lang/Object;)Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    move-result-object v1

    invoke-virtual {v0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->play(Lcom/github/tvbox/osc/mobile/data/PlayRequest;)V

    return-void
.end method

.method public final updateEpisodeTitle(Ljava/lang/String;)V
    .registers 2

    invoke-virtual {p1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    .line 1008
    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setEpisodeTitle(Ljava/lang/String;)V

    return-void
.end method

.method public final updateLongPressSpeed(F)V
    .registers 2

    .line 1642
    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setLongPressSpeed(F)V

    .line 1643
    sget-object p0, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->INSTANCE:Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->setLongPressSpeed(F)V

    return-void
.end method

.method public final updateOsdFontSize(I)V
    .registers 4

    const/16 v0, 0x8

    const/16 v1, 0x18

    .line 1662
    invoke-static {p1, v0, v1}, Lkotlin/ranges/RangesKt___RangesKt;->coerceIn(III)I

    move-result p1

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setOsdFontSize(I)V

    .line 1663
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getOsdFontSize()I

    move-result p0

    invoke-static {p0}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object p0

    const-string p1, "mobile_osd_font"

    invoke-static {p1, p0}, Lcom/orhanobut/hawk/Hawk;->put(Ljava/lang/String;Ljava/lang/Object;)Z

    return-void
.end method

.method public final updateRepeat(Lcom/github/tvbox/osc/mobile/ui/player/RepeatMode;)V
    .registers 2

    invoke-virtual {p1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    .line 1637
    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setRepeat(Lcom/github/tvbox/osc/mobile/ui/player/RepeatMode;)V

    .line 1638
    const-string p0, "mobile_play_repeat"

    invoke-virtual {p1}, Ljava/lang/Enum;->name()Ljava/lang/String;

    move-result-object p1

    invoke-static {p0, p1}, Lcom/orhanobut/hawk/Hawk;->put(Ljava/lang/String;Ljava/lang/Object;)Z

    return-void
.end method

.method public final updateScale(I)V
    .registers 4

    .line 750
    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setScale(I)V

    .line 751
    const-string v0, "play_scale"

    invoke-static {p1}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v1

    invoke-static {v0, v1}, Lcom/orhanobut/hawk/Hawk;->put(Ljava/lang/String;Ljava/lang/Object;)Z

    .line 752
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0, p1}, Lxyz/doikki/videoplayer/player/VideoView;->setScreenScaleType(I)V

    .line 753
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->syncVideoSize()V

    return-void
.end method

.method public final updateSpeed(F)V
    .registers 3

    .line 739
    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setSpeed(F)V

    .line 740
    const-string v0, "play_speed"

    invoke-static {p1}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object p1

    invoke-static {v0, p1}, Lcom/orhanobut/hawk/Hawk;->put(Ljava/lang/String;Ljava/lang/Object;)Z

    .line 741
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->applyPlaybackSpeed()V

    return-void
.end method

.method public final updateSubtitleVisibility()V
    .registers 6

    .line 1325
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getMedia3Available()Z

    move-result v0

    const/4 v1, 0x0

    if-eqz v0, :cond_39

    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {v0}, Lcom/github/tvbox/osc/player/MyVideoView;->getMediaPlayer()Lxyz/doikki/videoplayer/player/AbstractPlayer;

    move-result-object v0

    instance-of v0, v0, Lcom/github/tvbox/osc/player/ExoPlayer;

    if-eqz v0, :cond_39

    .line 1326
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    const/4 v2, 0x0

    if-eqz v0, :cond_1b

    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getSubtitle()Ljava/lang/String;

    move-result-object v0

    goto :goto_1c

    :cond_1b
    move-object v0, v2

    :goto_1c
    if-eqz v0, :cond_37

    invoke-static {v0}, Lkotlin/text/StringsKt__StringsKt;->isBlank(Ljava/lang/CharSequence;)Z

    move-result v0

    if-eqz v0, :cond_25

    goto :goto_37

    :cond_25
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    if-eqz v0, :cond_2d

    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getSubtitle()Ljava/lang/String;

    move-result-object v2

    :cond_2d
    if-nez v2, :cond_31

    const-string v2, ""

    :cond_31
    invoke-virtual {p0, v2}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->isPgsSubtitle(Ljava/lang/String;)Z

    move-result v0

    if-eqz v0, :cond_39

    :cond_37
    :goto_37
    const/4 v0, 0x1

    goto :goto_3a

    :cond_39
    move v0, v1

    .line 1327
    :goto_3a
    iget-object v2, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->exoSubtitleView:Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSubtitleOn()Z

    move-result v3

    const/16 v4, 0x8

    if-eqz v3, :cond_48

    if-eqz v0, :cond_48

    move v3, v1

    goto :goto_49

    :cond_48
    move v3, v4

    :goto_49
    invoke-virtual {v2, v3}, Landroid/view/View;->setVisibility(I)V

    .line 1328
    iget-object v2, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->subtitleView:Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getSubtitleOn()Z

    move-result p0

    if-eqz p0, :cond_57

    if-nez v0, :cond_57

    goto :goto_58

    :cond_57
    move v1, v4

    :goto_58
    invoke-virtual {v2, v1}, Landroid/view/View;->setVisibility(I)V

    return-void
.end method

.method public final updateVideoDecode(I)V
    .registers 3

    .line 1341
    sget-object v0, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->INSTANCE:Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;

    invoke-virtual {v0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->setVideoDecode(I)V

    .line 1342
    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackPrefs;->getVideoDecode()I

    move-result p1

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setVideoDecode(I)V

    .line 1343
    iget-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;

    invoke-virtual {p1}, Lcom/github/tvbox/osc/player/MyVideoView;->getMediaPlayer()Lxyz/doikki/videoplayer/player/AbstractPlayer;

    move-result-object p1

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->installedExo(Lxyz/doikki/videoplayer/player/AbstractPlayer;)Lcom/github/tvbox/osc/player/ExoPlayer;

    move-result-object p1

    if-eqz p1, :cond_23

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getAudioDecode()I

    move-result v0

    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getVideoDecode()I

    move-result p0

    invoke-virtual {p1, v0, p0}, Lxyz/doikki/videoplayer/exo/ExoMediaPlayer;->setDecodeModes(II)V

    :cond_23
    return-void
.end method

.method public final updateWatchTime(ZZ)V
    .registers 8

    .line 1749
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->watchTimer:Lcom/github/tvbox/osc/mobile/ui/player/PlaybackWatchTimer;

    invoke-static {}, Landroid/os/SystemClock;->elapsedRealtime()J

    move-result-wide v1

    invoke-virtual {v0, v1, v2, p1}, Lcom/github/tvbox/osc/mobile/ui/player/PlaybackWatchTimer;->update(JZ)J

    move-result-wide v0

    .line 1750
    iget-object v2, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    if-eqz v2, :cond_34

    invoke-virtual {v2}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->getHistoryApi()Ljava/lang/String;

    move-result-object v2

    if-nez v2, :cond_15

    goto :goto_34

    :cond_15
    const-wide/16 v3, 0x0

    cmp-long v3, v0, v3

    if-lez v3, :cond_20

    .line 1751
    sget-object v3, Lcom/github/tvbox/osc/mobile/data/WatchTimeStore;->INSTANCE:Lcom/github/tvbox/osc/mobile/data/WatchTimeStore;

    invoke-virtual {v3, v2, v0, v1}, Lcom/github/tvbox/osc/mobile/data/WatchTimeStore;->addWatchedTime(Ljava/lang/String;J)V

    .line 1752
    :cond_20
    iget-boolean v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->watchTimeActive:Z

    if-eqz v0, :cond_28

    if-nez p1, :cond_28

    const/4 v0, 0x1

    goto :goto_29

    :cond_28
    const/4 v0, 0x0

    .line 1753
    :goto_29
    iput-boolean p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->watchTimeActive:Z

    if-nez p2, :cond_2f

    if-eqz v0, :cond_34

    .line 1754
    :cond_2f
    sget-object p0, Lcom/github/tvbox/osc/mobile/data/WatchTimeStore;->INSTANCE:Lcom/github/tvbox/osc/mobile/data/WatchTimeStore;

    invoke-virtual {p0, v2}, Lcom/github/tvbox/osc/mobile/data/WatchTimeStore;->flush(Ljava/lang/String;)V

    :cond_34
    :goto_34
    return-void
.end method

.method public final useAutoMatchedDanmaku(Ljava/lang/String;)V
    .registers 9

    invoke-virtual {p1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    .line 1201
    invoke-static {p1}, Lkotlin/text/StringsKt__StringsKt;->isBlank(Ljava/lang/CharSequence;)Z

    move-result v0

    if-eqz v0, :cond_a

    return-void

    .line 1202
    :cond_a
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;

    if-eqz v0, :cond_11

    invoke-virtual {v0, p1}, Lcom/github/tvbox/osc/mobile/data/PlayRequest;->setDanmaku(Ljava/lang/String;)V

    .line 1204
    :cond_11
    invoke-static {}, Lcom/github/tvbox/osc/util/DanmuHelper;->isOpen()Z

    move-result v0

    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setDanmakuOn(Z)V

    .line 1207
    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getTitle()Ljava/lang/String;

    move-result-object v3

    .line 1205
    new-instance v5, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$9b6132b36c219ff20ecf53d66fa52f39;

    invoke-direct {v5, p0}, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$9b6132b36c219ff20ecf53d66fa52f39;-><init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V

    new-instance v6, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$d069d4a7388d1521f7c1d2d9ffa44ff0;

    invoke-direct {v6, p0}, Lcom/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$d069d4a7388d1521f7c1d2d9ffa44ff0;-><init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V

    const-string v4, ""

    move-object v1, p0

    move-object v2, p1

    invoke-virtual/range {v1 .. v6}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->loadDanmaku(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function1;)V

    return-void
.end method

.method private bindMpvTracks()V
    .registers 5
    const-string v0, "mpv"

    invoke-static {v0}, Lcom/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap;->hasCapability(Ljava/lang/String;)Z

    move-result v0

    if-eqz v0, :done
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;
    invoke-virtual {v0}, Lcom/github/tvbox/osc/player/MyVideoView;->getMediaPlayer()Lxyz/doikki/videoplayer/player/AbstractPlayer;
    move-result-object v0
    instance-of v1, v0, Lcom/koreplay/player/mpv/MpvPlayer;
    if-eqz v1, :done
    check-cast v0, Lcom/koreplay/player/mpv/MpvPlayer;
    iget-object v1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->mpvTracksRevision$delegate:Landroidx/compose/runtime/MutableIntState;
    new-instance v2, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$MpvTracksChanged;
    invoke-direct {v2, p0, v0, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$MpvTracksChanged;-><init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Lxyz/doikki/videoplayer/player/AbstractPlayer;Landroidx/compose/runtime/MutableIntState;)V
    invoke-virtual {v0, v2}, Lcom/koreplay/player/mpv/MpvPlayer;->setOnTracksChangedListener(Ljava/lang/Runnable;)V
    # FILE_LOADED may publish its first snapshot before the PREPARED binding.
    invoke-interface {v1}, Landroidx/compose/runtime/IntState;->getIntValue()I
    move-result v2
    add-int/lit8 v2, v2, 0x1
    invoke-interface {v1, v2}, Landroidx/compose/runtime/MutableIntState;->setIntValue(I)V
    :done
    return-void
.end method

.method private clearMpvTracks()V
    .registers 4
    const-string v0, "mpv"

    invoke-static {v0}, Lcom/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap;->hasCapability(Ljava/lang/String;)Z

    move-result v0

    if-eqz v0, :invalidate
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;
    invoke-virtual {v0}, Lcom/github/tvbox/osc/player/MyVideoView;->getMediaPlayer()Lxyz/doikki/videoplayer/player/AbstractPlayer;
    move-result-object v0
    instance-of v1, v0, Lcom/koreplay/player/mpv/MpvPlayer;
    if-eqz v1, :invalidate
    check-cast v0, Lcom/koreplay/player/mpv/MpvPlayer;
    const/4 v1, 0x0
    invoke-virtual {v0, v1}, Lcom/koreplay/player/mpv/MpvPlayer;->setOnTracksChangedListener(Ljava/lang/Runnable;)V
    :invalidate
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->mpvTracksRevision$delegate:Landroidx/compose/runtime/MutableIntState;
    invoke-interface {v0}, Landroidx/compose/runtime/IntState;->getIntValue()I
    move-result v1
    add-int/lit8 v1, v1, 0x1
    invoke-interface {v0, v1}, Landroidx/compose/runtime/MutableIntState;->setIntValue(I)V
    return-void
.end method
