.class public final Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$1$1;
.super Lkotlin/coroutines/jvm/internal/SuspendLambda;
.source "SourceFile"

# interfaces
.implements Lkotlin/jvm/functions/Function2;


# annotations
.annotation system Ldalvik/annotation/EnclosingMethod;
    value = Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt;->PluginManagerScreen(Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerState;ZLkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function1;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function1;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;I)V
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x19
    name = null
.end annotation


# instance fields
.field final synthetic $highlighted$delegate:Landroidx/compose/runtime/MutableState;
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "Landroidx/compose/runtime/MutableState;"
        }
    .end annotation
.end field

.field label:I


# direct methods
.method public constructor <init>(Landroidx/compose/runtime/MutableState;Lkotlin/coroutines/Continuation;)V
    .registers 3
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "(",
            "Landroidx/compose/runtime/MutableState;",
            "Lkotlin/coroutines/Continuation;",
            ")V"
        }
    .end annotation

    iput-object p1, p0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$1$1;->$highlighted$delegate:Landroidx/compose/runtime/MutableState;

    const/4 p1, 0x2

    invoke-direct {p0, p1, p2}, Lkotlin/coroutines/jvm/internal/SuspendLambda;-><init>(ILkotlin/coroutines/Continuation;)V

    return-void
.end method


# virtual methods
.method public final create(Ljava/lang/Object;Lkotlin/coroutines/Continuation;)Lkotlin/coroutines/Continuation;
    .registers 3
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "(",
            "Ljava/lang/Object;",
            "Lkotlin/coroutines/Continuation;",
            ")",
            "Lkotlin/coroutines/Continuation;"
        }
    .end annotation

    new-instance p1, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$1$1;

    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$1$1;->$highlighted$delegate:Landroidx/compose/runtime/MutableState;

    invoke-direct {p1, p0, p2}, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$1$1;-><init>(Landroidx/compose/runtime/MutableState;Lkotlin/coroutines/Continuation;)V

    return-object p1
.end method

.method public bridge synthetic invoke(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
    .registers 3

    .line 0
    check-cast p1, Lkotlinx/coroutines/CoroutineScope;

    check-cast p2, Lkotlin/coroutines/Continuation;

    invoke-virtual {p0, p1, p2}, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$1$1;->invoke(Lkotlinx/coroutines/CoroutineScope;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;

    move-result-object p0

    return-object p0
.end method

.method public final invoke(Lkotlinx/coroutines/CoroutineScope;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;
    .registers 3
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "(",
            "Lkotlinx/coroutines/CoroutineScope;",
            "Lkotlin/coroutines/Continuation;",
            ")",
            "Ljava/lang/Object;"
        }
    .end annotation

    .line 0
    invoke-virtual {p0, p1, p2}, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$1$1;->create(Ljava/lang/Object;Lkotlin/coroutines/Continuation;)Lkotlin/coroutines/Continuation;

    move-result-object p0

    check-cast p0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$1$1;

    sget-object p1, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$1$1;->invokeSuspend(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object p0

    return-object p0
.end method

.method public final invokeSuspend(Ljava/lang/Object;)Ljava/lang/Object;
    .registers 5

    invoke-static {}, Lkotlin/coroutines/intrinsics/IntrinsicsKt__IntrinsicsKt;->getCOROUTINE_SUSPENDED()Ljava/lang/Object;

    move-result-object v0

    .line 98
    iget v1, p0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$1$1;->label:I

    const/4 v2, 0x1

    if-eqz v1, :cond_16

    if-ne v1, v2, :cond_f

    invoke-static {p1}, Lkotlin/ResultKt;->throwOnFailure(Ljava/lang/Object;)V

    goto :goto_2c

    :cond_f
    const-string p0, "call to \'resume\' before \'invoke\' with coroutine"

    invoke-static {p0}, Lokio/$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf;->m(Ljava/lang/String;)V

    const/4 p0, 0x0

    return-object p0

    :cond_16
    invoke-static {p1}, Lkotlin/ResultKt;->throwOnFailure(Ljava/lang/Object;)V

    .line 99
    iget-object p1, p0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$1$1;->$highlighted$delegate:Landroidx/compose/runtime/MutableState;

    # invokes: Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt;->PluginManagerScreen$lambda$4(Landroidx/compose/runtime/MutableState;)Ljava/lang/String;
    invoke-static {p1}, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt;->access$PluginManagerScreen$lambda$4(Landroidx/compose/runtime/MutableState;)Ljava/lang/String;

    move-result-object p1

    if-eqz p1, :cond_32

    .line 100
    iput v2, p0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$1$1;->label:I

    const-wide/16 v1, 0x640

    invoke-static {v1, v2, p0}, Lkotlinx/coroutines/DelayKt;->delay(JLkotlin/coroutines/Continuation;)Ljava/lang/Object;

    move-result-object p1

    if-ne p1, v0, :cond_2c

    return-object v0

    .line 101
    :cond_2c
    :goto_2c
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$1$1;->$highlighted$delegate:Landroidx/compose/runtime/MutableState;

    const/4 p1, 0x0

    # invokes: Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt;->PluginManagerScreen$lambda$5(Landroidx/compose/runtime/MutableState;Ljava/lang/String;)V
    invoke-static {p0, p1}, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt;->access$PluginManagerScreen$lambda$5(Landroidx/compose/runtime/MutableState;Ljava/lang/String;)V

    .line 103
    :cond_32
    sget-object p0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    return-object p0
.end method
