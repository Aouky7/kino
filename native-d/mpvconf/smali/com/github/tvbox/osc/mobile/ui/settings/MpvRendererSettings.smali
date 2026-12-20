.class public final Lcom/github/tvbox/osc/mobile/ui/settings/MpvRendererSettings;
.super Ljava/lang/Object;
.source "MpvRendererSettings"

# interfaces
.implements Lkotlin/jvm/functions/Function3;


# instance fields
.field private final context:Landroid/content/Context;

.field private final mode:Landroidx/compose/runtime/MutableIntState;


# direct methods
.method public constructor <init>(Landroid/content/Context;I)V
    .registers 4

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    iput-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvRendererSettings;->context:Landroid/content/Context;

    invoke-static {p2}, Landroidx/compose/runtime/SnapshotIntStateKt;->mutableIntStateOf(I)Landroidx/compose/runtime/MutableIntState;

    move-result-object v0

    iput-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvRendererSettings;->mode:Landroidx/compose/runtime/MutableIntState;

    return-void
.end method

.method public static render(Landroidx/compose/runtime/Composer;)V
    .registers 10

    const v0, 0x4d505801    # 2.1845704E8f

    invoke-interface {p0, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    const-string v0, "mpv"

    invoke-static {v0}, Lcom/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap;->hasCapability(Ljava/lang/String;)Z

    move-result v0

    if-eqz v0, :cond_53

    invoke-static {}, Landroidx/compose/ui/platform/AndroidCompositionLocals_androidKt;->getLocalContext()Landroidx/compose/runtime/ProvidableCompositionLocal;

    move-result-object v0

    invoke-interface {p0, v0}, Landroidx/compose/runtime/Composer;->consume(Landroidx/compose/runtime/CompositionLocal;)Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Landroid/content/Context;

    invoke-static {v0}, Lcom/koreplay/player/mpv/MpvPlayer;->getRendererMode(Landroid/content/Context;)I

    move-result v1

    invoke-interface {p0, v0}, Landroidx/compose/runtime/Composer;->changedInstance(Ljava/lang/Object;)Z

    move-result v2

    invoke-interface {p0, v1}, Landroidx/compose/runtime/Composer;->changed(I)Z

    move-result v3

    or-int/2addr v2, v3

    invoke-interface {p0}, Landroidx/compose/runtime/Composer;->rememberedValue()Ljava/lang/Object;

    move-result-object v3

    if-nez v2, :cond_33

    sget-object v2, Landroidx/compose/runtime/Composer;->Companion:Landroidx/compose/runtime/Composer$Companion;

    invoke-virtual {v2}, Landroidx/compose/runtime/Composer$Companion;->getEmpty()Ljava/lang/Object;

    move-result-object v2

    if-ne v3, v2, :cond_3b

    :cond_33
    new-instance v3, Lcom/github/tvbox/osc/mobile/ui/settings/MpvRendererSettings;

    invoke-direct {v3, v0, v1}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvRendererSettings;-><init>(Landroid/content/Context;I)V

    invoke-interface {p0, v3}, Landroidx/compose/runtime/Composer;->updateRememberedValue(Ljava/lang/Object;)V

    :cond_3b
    const v0, 0x4d505802

    const/4 v1, 0x1

    const/16 v2, 0x36

    invoke-static {v0, v1, v3, p0, v2}, Landroidx/compose/runtime/internal/ComposableLambdaKt;->rememberComposableLambda(IZLjava/lang/Object;Landroidx/compose/runtime/Composer;I)Landroidx/compose/runtime/internal/ComposableLambda;

    move-result-object v4

    const/4 v0, 0x0

    const-string v1, "MPV \u6e32\u67d3\u5668"

    const-string v2, "\u4e0b\u6b21\u8d77\u64ad\u751f\u6548\uff1bgpu-next \u662f\u65b0\u6e32\u67d3\u5668\uff0c\u901a\u5e38\u66f4\u5feb\u3001HDR \u66f4\u597d"

    const/4 v3, 0x0

    move-object v5, p0

    const/16 v6, 0x61b0

    const/16 v7, 0x9

    invoke-static/range {v0 .. v7}, Lcom/github/tvbox/osc/mobile/ui/settings/SettingsKitKt;->SettingsBlock(Landroidx/compose/ui/Modifier;Ljava/lang/String;Ljava/lang/String;ZLkotlin/jvm/functions/Function3;Landroidx/compose/runtime/Composer;II)V

    :cond_53
    invoke-interface {p0}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    return-void
.end method


# virtual methods
.method public invoke(Ljava/lang/Object;)Ljava/lang/Object;
    .registers 5

    const-string v0, "mpv"

    invoke-static {v0}, Lcom/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap;->hasCapability(Ljava/lang/String;)Z

    move-result v0

    if-eqz v0, :cond_21

    check-cast p1, Ljava/lang/Number;

    invoke-virtual {p1}, Ljava/lang/Number;->intValue()I

    move-result v1

    if-ltz v1, :cond_21

    const/4 v2, 0x1

    if-gt v1, v2, :cond_21

    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvRendererSettings;->context:Landroid/content/Context;

    invoke-static {v0, v1}, Lcom/koreplay/player/mpv/MpvPlayer;->setRendererMode(Landroid/content/Context;I)V

    invoke-static {v0}, Lcom/koreplay/player/mpv/MpvPlayer;->getRendererMode(Landroid/content/Context;)I

    move-result v1

    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvRendererSettings;->mode:Landroidx/compose/runtime/MutableIntState;

    invoke-interface {v0, v1}, Landroidx/compose/runtime/MutableIntState;->setIntValue(I)V

    :cond_21
    sget-object v0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    return-object v0
.end method

.method public invoke(Ljava/lang/Object;Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
    .registers 13

    move-object v6, p2

    check-cast v6, Landroidx/compose/runtime/Composer;

    const v0, 0x4d505803    # 2.1845705E8f

    invoke-interface {v6, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    const-string v0, "mpv"

    invoke-static {v0}, Lcom/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap;->hasCapability(Ljava/lang/String;)Z

    move-result v0

    if-eqz v0, :cond_52

    const/4 v0, 0x0

    invoke-static {v0}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v0

    const-string v1, "gpu"

    invoke-static {v0, v1}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object v0

    const/4 v1, 0x1

    invoke-static {v1}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v1

    const-string v2, "gpu-next"

    invoke-static {v1, v2}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object v1

    filled-new-array {v0, v1}, [Lkotlin/Pair;

    move-result-object v0

    invoke-static {v0}, Lkotlin/collections/CollectionsKt__CollectionsKt;->listOf([Ljava/lang/Object;)Ljava/util/List;

    move-result-object v0

    iget-object v1, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvRendererSettings;->mode:Landroidx/compose/runtime/MutableIntState;

    invoke-interface {v1}, Landroidx/compose/runtime/IntState;->getIntValue()I

    move-result v1

    invoke-static {v1}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v1

    new-instance v2, Lcom/github/tvbox/osc/mobile/ui/settings/MpvRendererSettings$OnSelected;

    invoke-direct {v2, p0}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvRendererSettings$OnSelected;-><init>(Lcom/github/tvbox/osc/mobile/ui/settings/MpvRendererSettings;)V

    const/4 v3, 0x0

    const/4 v4, 0x0

    const/4 v5, 0x0

    const/4 v7, 0x6

    const/16 v8, 0x38

    invoke-static/range {v0 .. v8}, Lcom/github/tvbox/osc/mobile/ui/settings/SettingsKitKt;->SettingsChoices(Ljava/util/List;Ljava/lang/Object;Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;IZLandroidx/compose/runtime/Composer;II)V

    :cond_52
    invoke-interface {v6}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    sget-object v0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    return-object v0
.end method
