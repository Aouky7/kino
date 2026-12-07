.class public abstract synthetic Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$WhenMappings;
.super Ljava/lang/Object;
.source "SourceFile"


# annotations
.annotation system Ldalvik/annotation/EnclosingClass;
    value = Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt;
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x1019
    name = "WhenMappings"
.end annotation


# static fields
.field public static final synthetic $EnumSwitchMapping$0:[I

.field public static final synthetic $EnumSwitchMapping$1:[I


# direct methods
.method static constructor <clinit>()V
    .registers 5

    invoke-static {}, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginStatus;->values()[Lcom/github/tvbox/osc/mobile/plugins/manager/PluginStatus;

    move-result-object v0

    array-length v0, v0

    new-array v0, v0, [I

    const/4 v1, 0x1

    :try_start_8
    sget-object v2, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginStatus;->INSTALLED:Lcom/github/tvbox/osc/mobile/plugins/manager/PluginStatus;

    invoke-virtual {v2}, Ljava/lang/Enum;->ordinal()I

    move-result v2

    aput v1, v0, v2
    :try_end_10
    .catch Ljava/lang/NoSuchFieldError; {:try_start_8 .. :try_end_10} :catch_10

    :catch_10
    const/4 v2, 0x2

    :try_start_11
    sget-object v3, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginStatus;->FAILED:Lcom/github/tvbox/osc/mobile/plugins/manager/PluginStatus;

    invoke-virtual {v3}, Ljava/lang/Enum;->ordinal()I

    move-result v3

    aput v2, v0, v3
    :try_end_19
    .catch Ljava/lang/NoSuchFieldError; {:try_start_11 .. :try_end_19} :catch_19

    :catch_19
    :try_start_19
    sget-object v3, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginStatus;->MISSING:Lcom/github/tvbox/osc/mobile/plugins/manager/PluginStatus;

    invoke-virtual {v3}, Ljava/lang/Enum;->ordinal()I

    move-result v3

    const/4 v4, 0x3

    aput v4, v0, v3
    :try_end_22
    .catch Ljava/lang/NoSuchFieldError; {:try_start_19 .. :try_end_22} :catch_22

    :catch_22
    sput-object v0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$WhenMappings;->$EnumSwitchMapping$0:[I

    invoke-static {}, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginOperation;->values()[Lcom/github/tvbox/osc/mobile/plugins/manager/PluginOperation;

    move-result-object v0

    array-length v0, v0

    new-array v0, v0, [I

    :try_start_2b
    sget-object v3, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginOperation;->DOWNLOADING:Lcom/github/tvbox/osc/mobile/plugins/manager/PluginOperation;

    invoke-virtual {v3}, Ljava/lang/Enum;->ordinal()I

    move-result v3

    aput v1, v0, v3
    :try_end_33
    .catch Ljava/lang/NoSuchFieldError; {:try_start_2b .. :try_end_33} :catch_33

    :catch_33
    :try_start_33
    sget-object v1, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginOperation;->INSTALLING:Lcom/github/tvbox/osc/mobile/plugins/manager/PluginOperation;

    invoke-virtual {v1}, Ljava/lang/Enum;->ordinal()I

    move-result v1

    aput v2, v0, v1
    :try_end_3b
    .catch Ljava/lang/NoSuchFieldError; {:try_start_33 .. :try_end_3b} :catch_3b

    :catch_3b
    sput-object v0, Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$WhenMappings;->$EnumSwitchMapping$1:[I

    return-void
.end method
