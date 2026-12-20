.class public final Lcom/github/tvbox/osc/mobile/ui/settings/MpvRendererSettings$OnSelected;
.super Ljava/lang/Object;
.source "MpvRendererSettings"

# interfaces
.implements Lkotlin/jvm/functions/Function1;


# instance fields
.field private final owner:Lcom/github/tvbox/osc/mobile/ui/settings/MpvRendererSettings;


# direct methods
.method public constructor <init>(Lcom/github/tvbox/osc/mobile/ui/settings/MpvRendererSettings;)V
    .registers 2

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    iput-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvRendererSettings$OnSelected;->owner:Lcom/github/tvbox/osc/mobile/ui/settings/MpvRendererSettings;

    return-void
.end method


# virtual methods
.method public invoke(Ljava/lang/Object;)Ljava/lang/Object;
    .registers 3

    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvRendererSettings$OnSelected;->owner:Lcom/github/tvbox/osc/mobile/ui/settings/MpvRendererSettings;

    invoke-virtual {v0, p1}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvRendererSettings;->invoke(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v0

    return-object v0
.end method
