.class public final Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1;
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
.field final synthetic $context:Landroid/content/Context;

.field final synthetic $selfCheck$delegate:Landroidx/compose/runtime/MutableState;
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "Landroidx/compose/runtime/MutableState;"
        }
    .end annotation
.end field

.field final synthetic $selfCheckRunning$delegate:Landroidx/compose/runtime/MutableState;
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "Landroidx/compose/runtime/MutableState;"
        }
    .end annotation
.end field

.field private synthetic L$0:Ljava/lang/Object;

.field L$1:Ljava/lang/Object;

.field L$2:Ljava/lang/Object;

.field label:I


# direct methods
.method public constructor <init>(Landroid/content/Context;Landroidx/compose/runtime/MutableState;Landroidx/compose/runtime/MutableState;Lkotlin/coroutines/Continuation;)V
    .registers 5
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "(",
            "Landroid/content/Context;",
            "Landroidx/compose/runtime/MutableState;",
            "Landroidx/compose/runtime/MutableState;",
            "Lkotlin/coroutines/Continuation;",
            ")V"
        }
    .end annotation

    iput-object p1, p0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1;->$context:Landroid/content/Context;

    iput-object p2, p0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1;->$selfCheck$delegate:Landroidx/compose/runtime/MutableState;

    iput-object p3, p0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1;->$selfCheckRunning$delegate:Landroidx/compose/runtime/MutableState;

    const/4 p1, 0x2

    invoke-direct {p0, p1, p4}, Lkotlin/coroutines/jvm/internal/SuspendLambda;-><init>(ILkotlin/coroutines/Continuation;)V

    return-void
.end method


# virtual methods
.method public final create(Ljava/lang/Object;Lkotlin/coroutines/Continuation;)Lkotlin/coroutines/Continuation;
    .registers 6
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "(",
            "Ljava/lang/Object;",
            "Lkotlin/coroutines/Continuation;",
            ")",
            "Lkotlin/coroutines/Continuation;"
        }
    .end annotation

    new-instance v0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1;

    iget-object v1, p0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1;->$context:Landroid/content/Context;

    iget-object v2, p0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1;->$selfCheck$delegate:Landroidx/compose/runtime/MutableState;

    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1;->$selfCheckRunning$delegate:Landroidx/compose/runtime/MutableState;

    invoke-direct {v0, v1, v2, p0, p2}, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1;-><init>(Landroid/content/Context;Landroidx/compose/runtime/MutableState;Landroidx/compose/runtime/MutableState;Lkotlin/coroutines/Continuation;)V

    iput-object p1, v0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1;->L$0:Ljava/lang/Object;

    return-object v0
.end method

.method public bridge synthetic invoke(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
    .registers 3

    .line 0
    check-cast p1, Lkotlinx/coroutines/CoroutineScope;

    check-cast p2, Lkotlin/coroutines/Continuation;

    invoke-virtual {p0, p1, p2}, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1;->invoke(Lkotlinx/coroutines/CoroutineScope;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;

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
    invoke-virtual {p0, p1, p2}, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1;->create(Ljava/lang/Object;Lkotlin/coroutines/Continuation;)Lkotlin/coroutines/Continuation;

    move-result-object p0

    check-cast p0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1;

    sget-object p1, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1;->invokeSuspend(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object p0

    return-object p0
.end method

.method public final invokeSuspend(Ljava/lang/Object;)Ljava/lang/Object;
    .registers 9

    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1;->L$0:Ljava/lang/Object;

    check-cast v0, Lkotlinx/coroutines/CoroutineScope;

    invoke-static {}, Lkotlin/coroutines/intrinsics/IntrinsicsKt__IntrinsicsKt;->getCOROUTINE_SUSPENDED()Ljava/lang/Object;

    move-result-object v1

    .line 157
    iget v2, p0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1;->label:I

    const/4 v3, 0x1

    if-eqz v2, :cond_24

    if-ne v2, v3, :cond_1d

    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1;->L$2:Ljava/lang/Object;

    check-cast v0, Landroidx/compose/runtime/MutableState;

    iget-object v1, p0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1;->L$1:Ljava/lang/Object;

    check-cast v1, Lkotlinx/coroutines/CoroutineScope;

    :try_start_17
    invoke-static {p1}, Lkotlin/ResultKt;->throwOnFailure(Ljava/lang/Object;)V
    :try_end_1a
    .catchall {:try_start_17 .. :try_end_1a} :catchall_1b

    goto :goto_49

    :catchall_1b
    move-exception p1

    goto :goto_54

    :cond_1d
    const-string p0, "call to \'resume\' before \'invoke\' with coroutine"

    invoke-static {p0}, Lokio/$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf;->m(Ljava/lang/String;)V

    const/4 p0, 0x0

    return-object p0

    :cond_24
    invoke-static {p1}, Lkotlin/ResultKt;->throwOnFailure(Ljava/lang/Object;)V

    .line 158
    iget-object p1, p0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1;->$selfCheck$delegate:Landroidx/compose/runtime/MutableState;

    iget-object v2, p0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1;->$context:Landroid/content/Context;

    :try_start_2b
    sget-object v4, Lkotlin/Result;->Companion:Lkotlin/Result$Companion;

    sget-object v4, Lcom/github/tvbox/osc/mobile/plugins/manager/RuntimeSelfCheck;->INSTANCE:Lcom/github/tvbox/osc/mobile/plugins/manager/RuntimeSelfCheck;

    invoke-static {v0}, Lkotlin/coroutines/jvm/internal/SpillingKt;->nullOutSpilledVariable(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v5

    iput-object v5, p0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1;->L$0:Ljava/lang/Object;

    invoke-static {v0}, Lkotlin/coroutines/jvm/internal/SpillingKt;->nullOutSpilledVariable(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v0

    iput-object v0, p0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1;->L$1:Ljava/lang/Object;

    iput-object p1, p0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1;->L$2:Ljava/lang/Object;

    iput v3, p0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1;->label:I

    invoke-virtual {v4, v2, p0}, Lcom/github/tvbox/osc/mobile/plugins/manager/RuntimeSelfCheck;->collect(Landroid/content/Context;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;

    move-result-object v0
    :try_end_43
    .catchall {:try_start_2b .. :try_end_43} :catchall_50

    if-ne v0, v1, :cond_46

    return-object v1

    :cond_46
    move-object v6, v0

    move-object v0, p1

    move-object p1, v6

    :goto_49
    :try_start_49
    check-cast p1, Ljava/lang/String;

    invoke-static {p1}, Lkotlin/Result;->constructor-impl(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object p1
    :try_end_4f
    .catchall {:try_start_49 .. :try_end_4f} :catchall_1b

    goto :goto_5e

    :catchall_50
    move-exception v0

    move-object v6, v0

    move-object v0, p1

    move-object p1, v6

    :goto_54
    sget-object v1, Lkotlin/Result;->Companion:Lkotlin/Result$Companion;

    invoke-static {p1}, Lkotlin/ResultKt;->createFailure(Ljava/lang/Throwable;)Ljava/lang/Object;

    move-result-object p1

    invoke-static {p1}, Lkotlin/Result;->constructor-impl(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object p1

    .line 159
    :goto_5e
    invoke-static {p1}, Lkotlin/Result;->exceptionOrNull-impl(Ljava/lang/Object;)Ljava/lang/Throwable;

    move-result-object v1

    if-nez v1, :cond_65

    goto :goto_79

    :cond_65
    invoke-virtual {v1}, Ljava/lang/Throwable;->getMessage()Ljava/lang/String;

    move-result-object p1

    if-nez p1, :cond_73

    invoke-virtual {v1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    move-result-object p1

    invoke-virtual {p1}, Ljava/lang/Class;->getSimpleName()Ljava/lang/String;

    move-result-object p1

    :cond_73
    const-string v1, "\u81ea\u68c0\u5931\u8d25\uff1a"

    invoke-virtual {v1, p1}, Ljava/lang/String;->concat(Ljava/lang/String;)Ljava/lang/String;

    move-result-object p1

    :goto_79
    check-cast p1, Ljava/lang/String;

    .line 158
    # invokes: Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt;->PluginManagerScreen$lambda$8(Landroidx/compose/runtime/MutableState;Ljava/lang/String;)V
    invoke-static {v0, p1}, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt;->access$PluginManagerScreen$lambda$8(Landroidx/compose/runtime/MutableState;Ljava/lang/String;)V

    .line 160
    iget-object p0, p0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1;->$selfCheckRunning$delegate:Landroidx/compose/runtime/MutableState;

    const/4 p1, 0x0

    # invokes: Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt;->PluginManagerScreen$lambda$11(Landroidx/compose/runtime/MutableState;Z)V
    invoke-static {p0, p1}, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt;->access$PluginManagerScreen$lambda$11(Landroidx/compose/runtime/MutableState;Z)V

    .line 161
    sget-object p0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    return-object p0
.end method
