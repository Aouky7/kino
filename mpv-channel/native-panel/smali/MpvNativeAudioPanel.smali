.class public final Lcom/github/tvbox/osc/mobile/ui/player/MpvNativeAudioPanel;
.super Ljava/lang/Object;
.implements Lkotlin/jvm/functions/Function3;

.field private final session:Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;
.field private final dismiss:Lkotlin/jvm/functions/Function0;

.method public constructor <init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Lkotlin/jvm/functions/Function0;)V
    .registers 3
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V
    iput-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/MpvNativeAudioPanel;->session:Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;
    iput-object p2, p0, Lcom/github/tvbox/osc/mobile/ui/player/MpvNativeAudioPanel;->dismiss:Lkotlin/jvm/functions/Function0;
    return-void
.end method

.method public invoke(Ljava/lang/Object;Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
    .registers 6
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/MpvNativeAudioPanel;->session:Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;
    iget-object v1, p0, Lcom/github/tvbox/osc/mobile/ui/player/MpvNativeAudioPanel;->dismiss:Lkotlin/jvm/functions/Function0;
    check-cast p2, Landroidx/compose/runtime/Composer;
    invoke-static {v0, v1, p2}, Lcom/github/tvbox/osc/mobile/ui/player/MpvNativeAudioPanel;->content(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;)V
    sget-object v0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;
    return-object v0
.end method

.method public static render(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/unit/Dp;ZZLandroidx/compose/runtime/Composer;)V
    .registers 23
    move-object/from16 v13, p6
    const v0, 0x4d505621
    invoke-interface {v13, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V
    new-instance v0, Lcom/github/tvbox/osc/mobile/ui/player/MpvNativeAudioPanel;
    move-object/from16 v1, p0
    move-object/from16 v2, p1
    invoke-direct {v0, v1, v2}, Lcom/github/tvbox/osc/mobile/ui/player/MpvNativeAudioPanel;-><init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Lkotlin/jvm/functions/Function0;)V
    const v1, 0x4d505622
    const/4 v2, 0x1
    const/16 v3, 0x36
    invoke-static {v1, v2, v0, v13, v3}, Landroidx/compose/runtime/internal/ComposableLambdaKt;->rememberComposableLambda(IZLjava/lang/Object;Landroidx/compose/runtime/Composer;I)Landroidx/compose/runtime/internal/ComposableLambda;
    move-result-object v9
    const v0, 0x4d505624
    invoke-interface {v13, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V
    const/4 v3, 0x0
    move/from16 v0, p5
    if-nez v0, :height_ready
    const/4 v0, 0x0
    invoke-static {v13, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSheetsKt;->playerMaxHeight(Landroidx/compose/runtime/Composer;I)Landroidx/compose/ui/unit/Dp;
    move-result-object v3
    :height_ready
    invoke-interface {v13}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V
    new-instance v7, Lcom/github/tvbox/osc/mobile/ui/player/MpvNativeAudioAction;
    move-object/from16 v0, p1
    move-object/from16 v1, p2
    const/4 v2, 0x1
    invoke-direct {v7, v0, v1, v2}, Lcom/github/tvbox/osc/mobile/ui/player/MpvNativeAudioAction;-><init>(Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function1;Z)V
    const-string v0, "音频同步"
    const/4 v1, 0x0
    const/4 v2, 0x0
    move-object/from16 v4, p3
    const/4 v5, 0x0
    move/from16 v6, p4
    move-object/from16 v8, p1
    move-object v10, v13
    const v11, 0x30000006
    const/16 v12, 0x26
    invoke-static/range {v0 .. v12}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerPanelKt;->PlayerPanel-vVIl1s8(Ljava/lang/String;Ljava/lang/String;ZLandroidx/compose/ui/unit/Dp;Landroidx/compose/ui/unit/Dp;ZZLkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function3;Landroidx/compose/runtime/Composer;II)V
    invoke-interface {v13}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V
    return-void
.end method

.method public static content(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;)V
    .registers 16
    const v0, 0x4d505623
    invoke-interface {p2, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V
    invoke-interface {p2, p0}, Landroidx/compose/runtime/Composer;->changedInstance(Ljava/lang/Object;)Z
    move-result v0
    invoke-interface {p2, p1}, Landroidx/compose/runtime/Composer;->changedInstance(Ljava/lang/Object;)Z
    move-result v1
    or-int/2addr v0, v1
    invoke-interface {p2}, Landroidx/compose/runtime/Composer;->rememberedValue()Ljava/lang/Object;
    move-result-object v10
    if-nez v0, :create_state
    sget-object v0, Landroidx/compose/runtime/Composer;->Companion:Landroidx/compose/runtime/Composer$Companion;
    invoke-virtual {v0}, Landroidx/compose/runtime/Composer$Companion;->getEmpty()Ljava/lang/Object;
    move-result-object v0
    if-ne v10, v0, :state_ready
    :create_state
    new-instance v10, Lcom/github/tvbox/osc/mobile/ui/player/MpvNativeAudioState;
    invoke-direct {v10, p0, p1}, Lcom/github/tvbox/osc/mobile/ui/player/MpvNativeAudioState;-><init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Lkotlin/jvm/functions/Function0;)V
    invoke-interface {p2, v10}, Landroidx/compose/runtime/Composer;->updateRememberedValue(Ljava/lang/Object;)V
    :state_ready
    check-cast v10, Lcom/github/tvbox/osc/mobile/ui/player/MpvNativeAudioState;
    const/4 v0, 0x0
    invoke-static {v10, v10, p2, v0}, Landroidx/compose/runtime/EffectsKt;->DisposableEffect(Ljava/lang/Object;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;I)V
    iget-object v0, v10, Lcom/github/tvbox/osc/mobile/ui/player/MpvNativeAudioState;->snapshot:Landroidx/compose/runtime/MutableState;
    invoke-interface {v0}, Landroidx/compose/runtime/State;->getValue()Ljava/lang/Object;
    move-result-object v9
    check-cast v9, [Ljava/lang/String;

    const-string v0, "当前延时"
    const/4 v2, 0x0
    aget-object v1, v9, v2
    const/4 v3, 0x6
    invoke-static {v0, v1, p2, v3}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerPanelKt;->PanelInfo(Ljava/lang/String;Ljava/lang/String;Landroidx/compose/runtime/Composer;I)V
    const-string v0, "调整状态"
    const/4 v2, 0x1
    aget-object v1, v9, v2
    invoke-static {v0, v1, p2, v3}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerPanelKt;->PanelInfo(Ljava/lang/String;Ljava/lang/String;Landroidx/compose/runtime/Composer;I)V
    const-string v0, "声音提前"
    const-string v1, "每次 −50 ms"
    iget-object v2, v10, Lcom/github/tvbox/osc/mobile/ui/player/MpvNativeAudioState;->earlier:Lkotlin/jvm/functions/Function0;
    invoke-static {v0, v1, v2, p2}, Lcom/github/tvbox/osc/mobile/ui/player/MpvNativeAudioPanel;->row(Ljava/lang/String;Ljava/lang/String;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;)V
    const-string v0, "声音延后"
    const-string v1, "每次 +50 ms"
    iget-object v2, v10, Lcom/github/tvbox/osc/mobile/ui/player/MpvNativeAudioState;->later:Lkotlin/jvm/functions/Function0;
    invoke-static {v0, v1, v2, p2}, Lcom/github/tvbox/osc/mobile/ui/player/MpvNativeAudioPanel;->row(Ljava/lang/String;Ljava/lang/String;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;)V
    const-string v0, "归零"
    const-string v1, "恢复声音与画面的默认同步"
    iget-object v2, v10, Lcom/github/tvbox/osc/mobile/ui/player/MpvNativeAudioState;->reset:Lkotlin/jvm/functions/Function0;
    invoke-static {v0, v1, v2, p2}, Lcom/github/tvbox/osc/mobile/ui/player/MpvNativeAudioPanel;->row(Ljava/lang/String;Ljava/lang/String;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;)V
    const/4 v0, 0x0
    invoke-static {p2, v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerPanelKt;->PanelDivider(Landroidx/compose/runtime/Composer;I)V
    const-string v0, "音频信息"
    const/4 v1, 0x6
    invoke-static {v0, p2, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerPanelKt;->PanelSection(Ljava/lang/String;Landroidx/compose/runtime/Composer;I)V
    const-string v0, "源音频"
    const/4 v2, 0x2
    aget-object v1, v9, v2
    invoke-static {v0, v1, p2}, Lcom/github/tvbox/osc/mobile/ui/player/MpvNativeAudioPanel;->fields(Ljava/lang/String;Ljava/lang/String;Landroidx/compose/runtime/Composer;)V
    const-string v0, "MPV 输出参数"
    const/4 v2, 0x3
    aget-object v1, v9, v2
    invoke-static {v0, v1, p2}, Lcom/github/tvbox/osc/mobile/ui/player/MpvNativeAudioPanel;->fields(Ljava/lang/String;Ljava/lang/String;Landroidx/compose/runtime/Composer;)V
    const-string v0, "音调校正（MPV）"
    const/4 v2, 0x4
    aget-object v1, v9, v2
    const/4 v3, 0x6
    invoke-static {v0, v1, p2, v3}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerPanelKt;->PanelInfo(Ljava/lang/String;Ljava/lang/String;Landroidx/compose/runtime/Composer;I)V
    const v0, 0x4d505625
    invoke-interface {p2, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V
    const/4 v2, 0x5
    aget-object v1, v9, v2
    invoke-virtual {v1}, Ljava/lang/String;->isEmpty()Z
    move-result v0
    if-nez v0, :no_error
    const-string v0, "音频状态"
    invoke-static {v0, v1, p2, v3}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerPanelKt;->PanelInfo(Ljava/lang/String;Ljava/lang/String;Landroidx/compose/runtime/Composer;I)V
    :no_error
    invoke-interface {p2}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V
    const-string v0, "说明"
    const-string v1, "相对画面调整声音，范围 ±10000 ms，仅本次播放有效，切集归零。输出参数来自 MPV 回读。"
    const/16 v3, 0x36
    invoke-static {v0, v1, p2, v3}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerPanelKt;->PanelInfo(Ljava/lang/String;Ljava/lang/String;Landroidx/compose/runtime/Composer;I)V
    invoke-interface {p2}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V
    return-void
.end method

.method public static row(Ljava/lang/String;Ljava/lang/String;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;)V
    .registers 12
    move-object v0, p0
    move-object v1, p1
    const/4 v2, 0x0
    const/4 v3, 0x0
    move-object v4, p2
    move-object v5, p3
    const/4 v6, 0x0
    const/16 v7, 0x8
    invoke-static/range {v0 .. v7}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerPanelKt;->PanelRow(Ljava/lang/String;Ljava/lang/String;ZLandroidx/compose/ui/graphics/vector/ImageVector;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;II)V
    return-void
.end method

.method public static fields(Ljava/lang/String;Ljava/lang/String;Landroidx/compose/runtime/Composer;)V
    .registers 6
    const-string v0, "；"
    const-string v1, "\n"
    invoke-virtual {p1, v0, v1}, Ljava/lang/String;->replace(Ljava/lang/CharSequence;Ljava/lang/CharSequence;)Ljava/lang/String;
    move-result-object v0
    const/4 v1, 0x0
    invoke-static {p0, v0, p2, v1}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerPanelKt;->PanelInfo(Ljava/lang/String;Ljava/lang/String;Landroidx/compose/runtime/Composer;I)V
    return-void
.end method
