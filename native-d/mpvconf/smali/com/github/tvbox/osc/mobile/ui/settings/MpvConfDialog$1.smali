.class Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$1;
.super Ljava/lang/Object;
.source "MpvConfDialog.java"

# interfaces
.implements Landroid/view/View$OnClickListener;


# annotations
.annotation system Ldalvik/annotation/EnclosingMethod;
    value = Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->open(Landroid/content/Context;)V
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x0
    name = null
.end annotation


# instance fields
.field final synthetic val$context:Landroid/content/Context;

.field final synthetic val$edit:Landroid/widget/EditText;


# direct methods
.method constructor <init>(Landroid/content/Context;Landroid/widget/EditText;)V
    .registers 3
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "()V"
        }
    .end annotation

    .line 166
    iput-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$1;->val$context:Landroid/content/Context;

    iput-object p2, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$1;->val$edit:Landroid/widget/EditText;

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method


# virtual methods
.method public onClick(Landroid/view/View;)V
    .registers 3

    .line 167
    iget-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$1;->val$context:Landroid/content/Context;

    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$1;->val$edit:Landroid/widget/EditText;

    # invokes: Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->pick(Landroid/content/Context;Landroid/widget/EditText;)V
    invoke-static {p1, v0}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->access$000(Landroid/content/Context;Landroid/widget/EditText;)V

    return-void
.end method
