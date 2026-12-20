.class Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$4;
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

.field final synthetic val$dialog:Landroid/app/Dialog;

.field final synthetic val$edit:Landroid/widget/EditText;


# direct methods
.method constructor <init>(Landroid/content/Context;Landroid/widget/EditText;Landroid/app/Dialog;)V
    .registers 4
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "()V"
        }
    .end annotation

    .line 175
    iput-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$4;->val$context:Landroid/content/Context;

    iput-object p2, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$4;->val$edit:Landroid/widget/EditText;

    iput-object p3, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$4;->val$dialog:Landroid/app/Dialog;

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method


# virtual methods
.method public onClick(Landroid/view/View;)V
    .registers 3

    .line 177
    iget-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$4;->val$context:Landroid/content/Context;

    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$4;->val$edit:Landroid/widget/EditText;

    invoke-virtual {v0}, Landroid/widget/EditText;->getText()Landroid/text/Editable;

    move-result-object v0

    invoke-virtual {v0}, Ljava/lang/Object;->toString()Ljava/lang/String;

    move-result-object v0

    invoke-static {p1, v0}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->write(Landroid/content/Context;Ljava/lang/String;)Z

    .line 178
    iget-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$4;->val$dialog:Landroid/app/Dialog;

    invoke-virtual {p1}, Landroid/app/Dialog;->dismiss()V

    .line 179
    return-void
.end method
