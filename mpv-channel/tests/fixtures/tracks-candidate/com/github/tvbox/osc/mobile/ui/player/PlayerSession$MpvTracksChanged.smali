.class public final synthetic Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$MpvTracksChanged;
.super Ljava/lang/Object;
.source "MpvTracksChanged"

# The adapter delivers this Runnable on MAIN; the getter reads revision in Compose.
.implements Ljava/lang/Runnable;

.field private final session:Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;
.field private final player:Lxyz/doikki/videoplayer/player/AbstractPlayer;
.field private final revision:Landroidx/compose/runtime/MutableIntState;

.method public constructor <init>(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Lxyz/doikki/videoplayer/player/AbstractPlayer;Landroidx/compose/runtime/MutableIntState;)V
    .registers 4
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V
    iput-object p1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$MpvTracksChanged;->session:Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;
    iput-object p2, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$MpvTracksChanged;->player:Lxyz/doikki/videoplayer/player/AbstractPlayer;
    iput-object p3, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$MpvTracksChanged;->revision:Landroidx/compose/runtime/MutableIntState;
    return-void
.end method

.method public final run()V
    .registers 4
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$MpvTracksChanged;->session:Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;
    invoke-virtual {v0}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getVideoView()Lcom/github/tvbox/osc/player/MyVideoView;
    move-result-object v0
    invoke-virtual {v0}, Lcom/github/tvbox/osc/player/MyVideoView;->getMediaPlayer()Lxyz/doikki/videoplayer/player/AbstractPlayer;
    move-result-object v0
    iget-object v1, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$MpvTracksChanged;->player:Lxyz/doikki/videoplayer/player/AbstractPlayer;
    if-ne v0, v1, :done
    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$MpvTracksChanged;->revision:Landroidx/compose/runtime/MutableIntState;
    invoke-interface {v0}, Landroidx/compose/runtime/IntState;->getIntValue()I
    move-result v1
    add-int/lit8 v1, v1, 0x1
    invoke-interface {v0, v1}, Landroidx/compose/runtime/MutableIntState;->setIntValue(I)V
    :done
    return-void
.end method
