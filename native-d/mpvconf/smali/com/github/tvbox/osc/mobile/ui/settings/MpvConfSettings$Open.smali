.class public final Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfSettings$Open;
.super Ljava/lang/Object;
.source "MpvConfSettings"

# interfaces
.implements Lkotlin/jvm/functions/Function0;


# instance fields
.field private final owner:Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfSettings;


# direct methods
.method public constructor <init>(Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfSettings;)V
    .registers 2

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    iput-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfSettings$Open;->owner:Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfSettings;

    return-void
.end method


# virtual methods
.method public invoke()Ljava/lang/Object;
    .registers 2

    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfSettings$Open;->owner:Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfSettings;

    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfSettings;->openDialog()V

    sget-object v0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;

    return-object v0
.end method
