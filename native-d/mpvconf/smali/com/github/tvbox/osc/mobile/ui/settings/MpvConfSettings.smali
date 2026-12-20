.class public final Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfSettings;
.super Ljava/lang/Object;
.source "MpvConfSettings"

# interfaces
.implements Lkotlin/jvm/functions/Function3;


# instance fields
.field private final context:Landroid/content/Context;


# direct methods
.method public constructor <init>(Landroid/content/Context;)V
    .registers 2

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    iput-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfSettings;->context:Landroid/content/Context;

    return-void
.end method

.method public static final render(Landroidx/compose/runtime/Composer;)V
    .registers 9

    const v0, 0x4d505701

    invoke-interface {p0, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    invoke-static {}, Landroidx/compose/ui/platform/AndroidCompositionLocals_androidKt;->getLocalContext()Landroidx/compose/runtime/ProvidableCompositionLocal;

    move-result-object v0

    invoke-interface {p0, v0}, Landroidx/compose/runtime/Composer;->consume(Landroidx/compose/runtime/CompositionLocal;)Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Landroid/content/Context;

    invoke-interface {p0, v0}, Landroidx/compose/runtime/Composer;->changedInstance(Ljava/lang/Object;)Z

    move-result v1

    invoke-interface {p0}, Landroidx/compose/runtime/Composer;->rememberedValue()Ljava/lang/Object;

    move-result-object v2

    if-nez v1, :cond_2b

    sget-object v1, Landroidx/compose/runtime/Composer;->Companion:Landroidx/compose/runtime/Composer$Companion;

    invoke-virtual {v1}, Landroidx/compose/runtime/Composer$Companion;->getEmpty()Ljava/lang/Object;

    move-result-object v1

    if-ne v2, v1, :cond_2e

    :cond_2b
    new-instance v2, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfSettings;

    invoke-direct {v2, v0}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfSettings;-><init>(Landroid/content/Context;)V

    invoke-interface {p0, v2}, Landroidx/compose/runtime/Composer;->updateRememberedValue(Ljava/lang/Object;)V

    :cond_2e
    const v0, 0x4d505702

    const/4 v1, 0x1

    const/16 v3, 0x36

    invoke-static {v0, v1, v2, p0, v3}, Landroidx/compose/runtime/internal/ComposableLambdaKt;->rememberComposableLambda(IZLjava/lang/Object;Landroidx/compose/runtime/Composer;I)Landroidx/compose/runtime/internal/ComposableLambda;

    move-result-object v4

    const/4 v0, 0x0

    const-string v1, "mpv.conf"

    const-string v2, "\u81ea\u5b9a\u4e49 mpv \u914d\u7f6e\uff0c\u4e0b\u6b21\u8d77\u64ad\u751f\u6548"

    const/4 v3, 0x0

    move-object v5, p0

    const/16 v6, 0x61b0

    const/16 v7, 0x9

    invoke-static/range {v0 .. v7}, Lcom/github/tvbox/osc/mobile/ui/settings/SettingsKitKt;->SettingsBlock(Landroidx/compose/ui/Modifier;Ljava/lang/String;Ljava/lang/String;ZLkotlin/jvm/functions/Function3;Landroidx/compose/runtime/Composer;II)V

    invoke-interface {p0}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    return-void
.end method


# virtual methods
.method public final openDialog()V
    .registers 2

    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfSettings;->context:Landroid/content/Context;

    invoke-static {v0}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->open(Landroid/content/Context;)V

    return-void
.end method

.method public invoke(Ljava/lang/Object;Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
    .registers 13

    check-cast p1, Landroidx/compose/foundation/layout/ColumnScope;

    move-object v6, p2

    check-cast v6, Landroidx/compose/runtime/Composer;

    check-cast p3, Ljava/lang/Number;

    invoke-virtual {p3}, Ljava/lang/Number;->intValue()I

    const v0, 0x4d505703

    invoke-interface {v6, v0}, Landroidx/compose/runtime/Composer;->startReplaceGroup(I)V

    new-instance v1, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfSettings$Open;

    invoke-direct {v1, p0}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfSettings$Open;-><init>(Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfSettings;)V

    const-string v0, "\u7f16\u8f91 mpv.conf"

    const/4 v2, 0x0

    const/4 v3, 0x0

    const/4 v4, 0x0

    const/4 v5, 0x0

    const/4 v7, 0x6

    const/16 v8, 0x3c

    invoke-static/range {v0 .. v8}, Lcom/github/tvbox/osc/mobile/ui/settings/SettingsKitKt;->SettingsPrimaryButton(Ljava/lang/String;Lkotlin/jvm/functions/Function0;Landroidx/compose/ui/Modifier;Landroidx/compose/ui/graphics/vector/ImageVector;ZZLandroidx/compose/runtime/Composer;II)V

    invoke-interface {v6}, Landroidx/compose/runtime/Composer;->endReplaceGroup()V

    sget-object v0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    return-object v0
.end method
