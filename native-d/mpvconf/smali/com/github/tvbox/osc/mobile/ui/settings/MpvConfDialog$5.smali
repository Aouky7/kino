.class Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$5;
.super Ljava/lang/Object;
.source "MpvConfDialog.java"

# interfaces
.implements Landroidx/activity/result/ActivityResultCallback;


# annotations
.annotation system Ldalvik/annotation/EnclosingMethod;
    value = Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->pick(Landroid/content/Context;Landroid/widget/EditText;)V
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x0
    name = null
.end annotation

.annotation system Ldalvik/annotation/Signature;
    value = {
        "Ljava/lang/Object;",
        "Landroidx/activity/result/ActivityResultCallback<",
        "Landroid/net/Uri;",
        ">;"
    }
.end annotation


# instance fields
.field final synthetic val$context:Landroid/content/Context;

.field final synthetic val$edit:Landroid/widget/EditText;

.field final synthetic val$key:Ljava/lang/String;

.field final synthetic val$registry:Landroidx/activity/result/ActivityResultRegistry;


# direct methods
.method constructor <init>(Landroidx/activity/result/ActivityResultRegistry;Ljava/lang/String;Landroid/content/Context;Landroid/widget/EditText;)V
    .registers 5
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "()V"
        }
    .end annotation

    .line 212
    iput-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$5;->val$registry:Landroidx/activity/result/ActivityResultRegistry;

    iput-object p2, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$5;->val$key:Ljava/lang/String;

    iput-object p3, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$5;->val$context:Landroid/content/Context;

    iput-object p4, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$5;->val$edit:Landroid/widget/EditText;

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method


# virtual methods
.method public onActivityResult(Landroid/net/Uri;)V
    .registers 4

    .line 214
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$5;->val$registry:Landroidx/activity/result/ActivityResultRegistry;

    iget-object v1, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$5;->val$key:Ljava/lang/String;

    invoke-virtual {v0, v1}, Landroidx/activity/result/ActivityResultRegistry;->unregister(Ljava/lang/String;)V

    .line 215
    if-nez p1, :cond_a

    return-void

    .line 216
    :cond_a
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$5;->val$context:Landroid/content/Context;

    # invokes: Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->readUri(Landroid/content/Context;Landroid/net/Uri;)Ljava/lang/String;
    invoke-static {v0, p1}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->access$100(Landroid/content/Context;Landroid/net/Uri;)Ljava/lang/String;

    move-result-object p1

    .line 217
    const/4 v0, 0x0

    if-nez p1, :cond_1f

    .line 218
    iget-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$5;->val$context:Landroid/content/Context;

    const-string v1, "\u65e0\u6cd5\u8bfb\u53d6\u6240\u9009\u6587\u4ef6"

    invoke-static {p1, v1, v0}, Landroid/widget/Toast;->makeText(Landroid/content/Context;Ljava/lang/CharSequence;I)Landroid/widget/Toast;

    move-result-object p1

    invoke-virtual {p1}, Landroid/widget/Toast;->show()V

    .line 219
    return-void

    .line 221
    :cond_1f
    iget-object v1, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$5;->val$edit:Landroid/widget/EditText;

    invoke-virtual {v1, p1}, Landroid/widget/EditText;->setText(Ljava/lang/CharSequence;)V

    .line 222
    iget-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$5;->val$context:Landroid/content/Context;

    const-string v1, "\u5df2\u8f7d\u5165\uff0c\u6309\u4fdd\u5b58\u751f\u6548"

    invoke-static {p1, v1, v0}, Landroid/widget/Toast;->makeText(Landroid/content/Context;Ljava/lang/CharSequence;I)Landroid/widget/Toast;

    move-result-object p1

    invoke-virtual {p1}, Landroid/widget/Toast;->show()V

    .line 223
    return-void
.end method

.method public bridge synthetic onActivityResult(Ljava/lang/Object;)V
    .registers 2
    .annotation system Ldalvik/annotation/MethodParameters;
        accessFlags = {
            0x1000
        }
        names = {
            null
        }
    .end annotation

    .line 212
    check-cast p1, Landroid/net/Uri;

    invoke-virtual {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$5;->onActivityResult(Landroid/net/Uri;)V

    return-void
.end method
