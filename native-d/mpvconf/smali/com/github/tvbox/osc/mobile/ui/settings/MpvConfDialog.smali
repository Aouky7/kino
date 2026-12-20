.class public final Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;
.super Ljava/lang/Object;
.source "MpvConfDialog.java"


# static fields
.field private static final ACCENT:I

.field private static final BG:I

.field private static final EDIT_TEXT:I

.field private static final FIELD:I

.field private static final FIELD_STROKE:I

.field private static final HINT:I

.field private static final LIMIT:I = 0x10000

.field private static final MUTED:I

.field private static final STROKE:I

.field private static final TEXT:I


# direct methods
.method static constructor <clinit>()V
    .registers 1

    .line 40
    const-string v0, "#1E1F24"

    invoke-static {v0}, Landroid/graphics/Color;->parseColor(Ljava/lang/String;)I

    move-result v0

    sput v0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->BG:I

    .line 41
    const-string v0, "#33FFFFFF"

    invoke-static {v0}, Landroid/graphics/Color;->parseColor(Ljava/lang/String;)I

    move-result v0

    sput v0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->STROKE:I

    .line 42
    const-string v0, "#F2F2F2"

    invoke-static {v0}, Landroid/graphics/Color;->parseColor(Ljava/lang/String;)I

    move-result v0

    sput v0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->TEXT:I

    .line 43
    const-string v0, "#9AA0A6"

    invoke-static {v0}, Landroid/graphics/Color;->parseColor(Ljava/lang/String;)I

    move-result v0

    sput v0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->MUTED:I

    .line 44
    const-string v0, "#2A2C33"

    invoke-static {v0}, Landroid/graphics/Color;->parseColor(Ljava/lang/String;)I

    move-result v0

    sput v0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->FIELD:I

    .line 45
    const-string v0, "#3A3C44"

    invoke-static {v0}, Landroid/graphics/Color;->parseColor(Ljava/lang/String;)I

    move-result v0

    sput v0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->FIELD_STROKE:I

    .line 46
    const-string v0, "#E8E8E8"

    invoke-static {v0}, Landroid/graphics/Color;->parseColor(Ljava/lang/String;)I

    move-result v0

    sput v0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->EDIT_TEXT:I

    .line 47
    const-string v0, "#70757A"

    invoke-static {v0}, Landroid/graphics/Color;->parseColor(Ljava/lang/String;)I

    move-result v0

    sput v0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->HINT:I

    .line 48
    const-string v0, "#7ED6A0"

    invoke-static {v0}, Landroid/graphics/Color;->parseColor(Ljava/lang/String;)I

    move-result v0

    sput v0, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->ACCENT:I

    return-void
.end method

.method private constructor <init>()V
    .registers 1

    .line 50
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method

.method static synthetic access$000(Landroid/content/Context;Landroid/widget/EditText;)V
    .registers 2

    .line 38
    invoke-static {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->pick(Landroid/content/Context;Landroid/widget/EditText;)V

    return-void
.end method

.method static synthetic access$100(Landroid/content/Context;Landroid/net/Uri;)Ljava/lang/String;
    .registers 2

    .line 38
    invoke-static {p0, p1}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->readUri(Landroid/content/Context;Landroid/net/Uri;)Ljava/lang/String;

    move-result-object p0

    return-object p0
.end method

.method private static actionButton(Landroid/content/Context;Ljava/lang/String;I)Landroid/widget/TextView;
    .registers 5

    .line 193
    invoke-virtual {p0}, Landroid/content/Context;->getResources()Landroid/content/res/Resources;

    move-result-object v0

    invoke-virtual {v0}, Landroid/content/res/Resources;->getDisplayMetrics()Landroid/util/DisplayMetrics;

    move-result-object v0

    iget v0, v0, Landroid/util/DisplayMetrics;->density:F

    .line 194
    new-instance v1, Landroid/widget/TextView;

    invoke-direct {v1, p0}, Landroid/widget/TextView;-><init>(Landroid/content/Context;)V

    .line 195
    invoke-virtual {v1, p1}, Landroid/widget/TextView;->setText(Ljava/lang/CharSequence;)V

    .line 196
    const/4 p0, 0x2

    const/high16 p1, 0x41700000    # 15.0f

    invoke-virtual {v1, p0, p1}, Landroid/widget/TextView;->setTextSize(IF)V

    .line 197
    invoke-virtual {v1, p2}, Landroid/widget/TextView;->setTextColor(I)V

    .line 198
    const/high16 p0, 0x41600000    # 14.0f

    mul-float/2addr p0, v0

    float-to-int p0, p0

    const/high16 p1, 0x41200000    # 10.0f

    mul-float/2addr v0, p1

    float-to-int p1, v0

    invoke-virtual {v1, p0, p1, p0, p1}, Landroid/widget/TextView;->setPadding(IIII)V

    .line 199
    const/4 p0, 0x1

    invoke-virtual {v1, p0}, Landroid/widget/TextView;->setClickable(Z)V

    .line 200
    invoke-virtual {v1, p0}, Landroid/widget/TextView;->setFocusable(Z)V

    .line 201
    return-object v1
.end method

.method public static clear(Landroid/content/Context;)Z
    .registers 2

    .line 79
    invoke-static {p0}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->confFile(Landroid/content/Context;)Ljava/io/File;

    move-result-object p0

    .line 80
    invoke-virtual {p0}, Ljava/io/File;->exists()Z

    move-result v0

    if-eqz v0, :cond_13

    invoke-virtual {p0}, Ljava/io/File;->delete()Z

    move-result p0

    if-eqz p0, :cond_11

    goto :goto_13

    :cond_11
    const/4 p0, 0x0

    goto :goto_14

    :cond_13
    :goto_13
    const/4 p0, 0x1

    :goto_14
    return p0
.end method

.method public static confFile(Landroid/content/Context;)Ljava/io/File;
    .registers 4

    .line 53
    new-instance v0, Ljava/io/File;

    new-instance v1, Ljava/io/File;

    invoke-virtual {p0}, Landroid/content/Context;->getFilesDir()Ljava/io/File;

    move-result-object p0

    const-string v2, "mpv"

    invoke-direct {v1, p0, v2}, Ljava/io/File;-><init>(Ljava/io/File;Ljava/lang/String;)V

    const-string p0, "mpv.conf"

    invoke-direct {v0, v1, p0}, Ljava/io/File;-><init>(Ljava/io/File;Ljava/lang/String;)V

    return-object v0
.end method

.method public static open(Landroid/content/Context;)V
    .registers 17

    .line 95
    move-object/from16 v0, p0

    if-nez v0, :cond_5

    return-void

    .line 96
    :cond_5
    invoke-virtual {v0}, Landroid/content/Context;->getResources()Landroid/content/res/Resources;

    move-result-object v1

    invoke-virtual {v1}, Landroid/content/res/Resources;->getDisplayMetrics()Landroid/util/DisplayMetrics;

    move-result-object v1

    iget v1, v1, Landroid/util/DisplayMetrics;->density:F

    .line 97
    new-instance v2, Landroid/app/Dialog;

    invoke-direct {v2, v0}, Landroid/app/Dialog;-><init>(Landroid/content/Context;)V

    .line 98
    const/4 v3, 0x1

    invoke-virtual {v2, v3}, Landroid/app/Dialog;->requestWindowFeature(I)Z

    .line 100
    new-instance v4, Landroid/widget/LinearLayout;

    invoke-direct {v4, v0}, Landroid/widget/LinearLayout;-><init>(Landroid/content/Context;)V

    .line 101
    invoke-virtual {v4, v3}, Landroid/widget/LinearLayout;->setOrientation(I)V

    .line 102
    new-instance v5, Landroid/graphics/drawable/GradientDrawable;

    invoke-direct {v5}, Landroid/graphics/drawable/GradientDrawable;-><init>()V

    .line 103
    sget v6, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->BG:I

    invoke-virtual {v5, v6}, Landroid/graphics/drawable/GradientDrawable;->setColor(I)V

    .line 104
    const/high16 v6, 0x41a00000    # 20.0f

    mul-float/2addr v6, v1

    invoke-virtual {v5, v6}, Landroid/graphics/drawable/GradientDrawable;->setCornerRadius(F)V

    .line 105
    float-to-int v7, v1

    invoke-static {v3, v7}, Ljava/lang/Math;->max(II)I

    move-result v8

    sget v9, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->STROKE:I

    invoke-virtual {v5, v8, v9}, Landroid/graphics/drawable/GradientDrawable;->setStroke(II)V

    .line 106
    invoke-virtual {v4, v5}, Landroid/widget/LinearLayout;->setBackground(Landroid/graphics/drawable/Drawable;)V

    .line 107
    float-to-int v5, v6

    const/high16 v6, 0x41900000    # 18.0f

    mul-float v8, v1, v6

    float-to-int v8, v8

    const/high16 v9, 0x41400000    # 12.0f

    mul-float v10, v1, v9

    float-to-int v11, v10

    invoke-virtual {v4, v5, v8, v5, v11}, Landroid/widget/LinearLayout;->setPadding(IIII)V

    .line 109
    new-instance v5, Landroid/widget/TextView;

    invoke-direct {v5, v0}, Landroid/widget/TextView;-><init>(Landroid/content/Context;)V

    .line 110
    const-string v8, "mpv.conf"

    invoke-virtual {v5, v8}, Landroid/widget/TextView;->setText(Ljava/lang/CharSequence;)V

    .line 111
    const/4 v8, 0x2

    invoke-virtual {v5, v8, v6}, Landroid/widget/TextView;->setTextSize(IF)V

    .line 112
    sget v6, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->TEXT:I

    invoke-virtual {v5, v6}, Landroid/widget/TextView;->setTextColor(I)V

    .line 113
    sget-object v6, Landroid/graphics/Typeface;->DEFAULT_BOLD:Landroid/graphics/Typeface;

    invoke-virtual {v5, v6}, Landroid/widget/TextView;->setTypeface(Landroid/graphics/Typeface;)V

    .line 114
    invoke-virtual {v4, v5}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;)V

    .line 116
    new-instance v5, Landroid/widget/TextView;

    invoke-direct {v5, v0}, Landroid/widget/TextView;-><init>(Landroid/content/Context;)V

    .line 117
    const-string v6, "\u6bcf\u884c key=value\uff0c\u4fdd\u5b58\u540e\u4e0b\u6b21\u8d77\u64ad\u751f\u6548"

    invoke-virtual {v5, v6}, Landroid/widget/TextView;->setText(Ljava/lang/CharSequence;)V

    .line 118
    invoke-virtual {v5, v8, v9}, Landroid/widget/TextView;->setTextSize(IF)V

    .line 119
    sget v6, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->MUTED:I

    invoke-virtual {v5, v6}, Landroid/widget/TextView;->setTextColor(I)V

    .line 120
    new-instance v6, Landroid/widget/LinearLayout$LayoutParams;

    const/4 v9, -0x1

    const/4 v12, -0x2

    invoke-direct {v6, v9, v12}, Landroid/widget/LinearLayout$LayoutParams;-><init>(II)V

    .line 122
    const/high16 v13, 0x40800000    # 4.0f

    mul-float/2addr v13, v1

    float-to-int v13, v13

    iput v13, v6, Landroid/widget/LinearLayout$LayoutParams;->topMargin:I

    .line 123
    invoke-virtual {v4, v5, v6}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V

    .line 125
    new-instance v5, Landroid/widget/EditText;

    invoke-direct {v5, v0}, Landroid/widget/EditText;-><init>(Landroid/content/Context;)V

    .line 126
    const v6, 0xa0001

    invoke-virtual {v5, v6}, Landroid/widget/EditText;->setInputType(I)V

    .line 128
    const/4 v6, 0x0

    invoke-virtual {v5, v6}, Landroid/widget/EditText;->setHorizontallyScrolling(Z)V

    .line 129
    const v13, 0x800033

    invoke-virtual {v5, v13}, Landroid/widget/EditText;->setGravity(I)V

    .line 130
    const/high16 v13, 0x41500000    # 13.0f

    invoke-virtual {v5, v8, v13}, Landroid/widget/EditText;->setTextSize(IF)V

    .line 131
    sget-object v8, Landroid/graphics/Typeface;->MONOSPACE:Landroid/graphics/Typeface;

    invoke-virtual {v5, v8}, Landroid/widget/EditText;->setTypeface(Landroid/graphics/Typeface;)V

    .line 132
    sget v8, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->EDIT_TEXT:I

    invoke-virtual {v5, v8}, Landroid/widget/EditText;->setTextColor(I)V

    .line 133
    sget v8, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->HINT:I

    invoke-virtual {v5, v8}, Landroid/widget/EditText;->setHintTextColor(I)V

    .line 134
    const-string v8, "volume-max=130\nprofile=high-quality\ndeband=yes"

    invoke-virtual {v5, v8}, Landroid/widget/EditText;->setHint(Ljava/lang/CharSequence;)V

    .line 135
    const/16 v8, 0x8

    invoke-virtual {v5, v8}, Landroid/widget/EditText;->setMinLines(I)V

    .line 136
    const/16 v8, 0x10

    invoke-virtual {v5, v8}, Landroid/widget/EditText;->setMaxLines(I)V

    .line 137
    invoke-virtual {v5, v11, v11, v11, v11}, Landroid/widget/EditText;->setPadding(IIII)V

    .line 138
    new-instance v11, Landroid/graphics/drawable/GradientDrawable;

    invoke-direct {v11}, Landroid/graphics/drawable/GradientDrawable;-><init>()V

    .line 139
    sget v13, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->FIELD:I

    invoke-virtual {v11, v13}, Landroid/graphics/drawable/GradientDrawable;->setColor(I)V

    .line 140
    invoke-virtual {v11, v10}, Landroid/graphics/drawable/GradientDrawable;->setCornerRadius(F)V

    .line 141
    invoke-static {v3, v7}, Ljava/lang/Math;->max(II)I

    move-result v7

    sget v10, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->FIELD_STROKE:I

    invoke-virtual {v11, v7, v10}, Landroid/graphics/drawable/GradientDrawable;->setStroke(II)V

    .line 142
    invoke-virtual {v5, v11}, Landroid/widget/EditText;->setBackground(Landroid/graphics/drawable/Drawable;)V

    .line 143
    invoke-static {v0}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->read(Landroid/content/Context;)Ljava/lang/String;

    move-result-object v7

    invoke-virtual {v5, v7}, Landroid/widget/EditText;->setText(Ljava/lang/CharSequence;)V

    .line 144
    new-instance v7, Landroid/widget/LinearLayout$LayoutParams;

    invoke-direct {v7, v9, v12}, Landroid/widget/LinearLayout$LayoutParams;-><init>(II)V

    .line 146
    const/high16 v10, 0x41600000    # 14.0f

    mul-float/2addr v10, v1

    float-to-int v10, v10

    iput v10, v7, Landroid/widget/LinearLayout$LayoutParams;->topMargin:I

    .line 147
    invoke-virtual {v4, v5, v7}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V

    .line 149
    new-instance v7, Landroid/widget/LinearLayout;

    invoke-direct {v7, v0}, Landroid/widget/LinearLayout;-><init>(Landroid/content/Context;)V

    .line 150
    invoke-virtual {v7, v6}, Landroid/widget/LinearLayout;->setOrientation(I)V

    .line 151
    invoke-virtual {v7, v8}, Landroid/widget/LinearLayout;->setGravity(I)V

    .line 152
    const-string v8, "\u5bfc\u5165"

    sget v10, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->ACCENT:I

    invoke-static {v0, v8, v10}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->actionButton(Landroid/content/Context;Ljava/lang/String;I)Landroid/widget/TextView;

    move-result-object v8

    .line 153
    const-string v10, "\u6e05\u7a7a"

    sget v11, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->ACCENT:I

    invoke-static {v0, v10, v11}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->actionButton(Landroid/content/Context;Ljava/lang/String;I)Landroid/widget/TextView;

    move-result-object v10

    .line 154
    const-string v11, "\u53d6\u6d88"

    sget v13, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->ACCENT:I

    invoke-static {v0, v11, v13}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->actionButton(Landroid/content/Context;Ljava/lang/String;I)Landroid/widget/TextView;

    move-result-object v11

    .line 155
    const-string v13, "\u4fdd\u5b58"

    sget v14, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->ACCENT:I

    invoke-static {v0, v13, v14}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->actionButton(Landroid/content/Context;Ljava/lang/String;I)Landroid/widget/TextView;

    move-result-object v13

    .line 156
    invoke-virtual {v7, v8}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;)V

    .line 157
    invoke-virtual {v7, v10}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;)V

    .line 158
    new-instance v14, Landroid/view/View;

    invoke-direct {v14, v0}, Landroid/view/View;-><init>(Landroid/content/Context;)V

    new-instance v15, Landroid/widget/LinearLayout$LayoutParams;

    const/high16 v9, 0x3f800000    # 1.0f

    invoke-direct {v15, v6, v3, v9}, Landroid/widget/LinearLayout$LayoutParams;-><init>(IIF)V

    invoke-virtual {v7, v14, v15}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V

    .line 159
    invoke-virtual {v7, v11}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;)V

    .line 160
    invoke-virtual {v7, v13}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;)V

    .line 161
    new-instance v3, Landroid/widget/LinearLayout$LayoutParams;

    const/4 v9, -0x1

    invoke-direct {v3, v9, v12}, Landroid/widget/LinearLayout$LayoutParams;-><init>(II)V

    .line 163
    const/high16 v9, 0x41200000    # 10.0f

    mul-float/2addr v1, v9

    float-to-int v1, v1

    iput v1, v3, Landroid/widget/LinearLayout$LayoutParams;->topMargin:I

    .line 164
    invoke-virtual {v4, v7, v3}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V

    .line 166
    new-instance v1, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$1;

    invoke-direct {v1, v0, v5}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$1;-><init>(Landroid/content/Context;Landroid/widget/EditText;)V

    invoke-virtual {v8, v1}, Landroid/widget/TextView;->setOnClickListener(Landroid/view/View$OnClickListener;)V

    .line 169
    new-instance v1, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$2;

    invoke-direct {v1, v5}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$2;-><init>(Landroid/widget/EditText;)V

    invoke-virtual {v10, v1}, Landroid/widget/TextView;->setOnClickListener(Landroid/view/View$OnClickListener;)V

    .line 172
    new-instance v1, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$3;

    invoke-direct {v1, v2}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$3;-><init>(Landroid/app/Dialog;)V

    invoke-virtual {v11, v1}, Landroid/widget/TextView;->setOnClickListener(Landroid/view/View$OnClickListener;)V

    .line 175
    new-instance v1, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$4;

    invoke-direct {v1, v0, v5, v2}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$4;-><init>(Landroid/content/Context;Landroid/widget/EditText;Landroid/app/Dialog;)V

    invoke-virtual {v13, v1}, Landroid/widget/TextView;->setOnClickListener(Landroid/view/View$OnClickListener;)V

    .line 182
    invoke-virtual {v2, v4}, Landroid/app/Dialog;->setContentView(Landroid/view/View;)V

    .line 183
    invoke-virtual {v2}, Landroid/app/Dialog;->getWindow()Landroid/view/Window;

    move-result-object v1

    .line 184
    if-eqz v1, :cond_18a

    .line 185
    new-instance v3, Landroid/graphics/drawable/ColorDrawable;

    invoke-direct {v3, v6}, Landroid/graphics/drawable/ColorDrawable;-><init>(I)V

    invoke-virtual {v1, v3}, Landroid/view/Window;->setBackgroundDrawable(Landroid/graphics/drawable/Drawable;)V

    .line 186
    invoke-virtual {v0}, Landroid/content/Context;->getResources()Landroid/content/res/Resources;

    move-result-object v0

    invoke-virtual {v0}, Landroid/content/res/Resources;->getDisplayMetrics()Landroid/util/DisplayMetrics;

    move-result-object v0

    iget v0, v0, Landroid/util/DisplayMetrics;->widthPixels:I

    int-to-float v0, v0

    const v3, 0x3f6b851f    # 0.92f

    mul-float/2addr v0, v3

    float-to-int v0, v0

    .line 187
    invoke-virtual {v1, v0, v12}, Landroid/view/Window;->setLayout(II)V

    .line 189
    :cond_18a
    invoke-virtual {v2}, Landroid/app/Dialog;->show()V

    .line 190
    return-void
.end method

.method private static pick(Landroid/content/Context;Landroid/widget/EditText;)V
    .registers 6

    .line 205
    invoke-static {p0}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->unwrap(Landroid/content/Context;)Landroid/app/Activity;

    move-result-object v0

    .line 206
    instance-of v1, v0, Landroidx/activity/result/ActivityResultRegistryOwner;

    if-nez v1, :cond_13

    .line 207
    const-string p1, "\u5f53\u524d\u754c\u9762\u4e0d\u652f\u6301\u9009\u62e9\u6587\u4ef6"

    const/4 v0, 0x0

    invoke-static {p0, p1, v0}, Landroid/widget/Toast;->makeText(Landroid/content/Context;Ljava/lang/CharSequence;I)Landroid/widget/Toast;

    move-result-object p0

    invoke-virtual {p0}, Landroid/widget/Toast;->show()V

    .line 208
    return-void

    .line 210
    :cond_13
    check-cast v0, Landroidx/activity/result/ActivityResultRegistryOwner;

    invoke-interface {v0}, Landroidx/activity/result/ActivityResultRegistryOwner;->getActivityResultRegistry()Landroidx/activity/result/ActivityResultRegistry;

    move-result-object v0

    .line 211
    new-instance v1, Ljava/lang/StringBuilder;

    invoke-direct {v1}, Ljava/lang/StringBuilder;-><init>()V

    const-string v2, "kore-mpvconf-import-"

    invoke-virtual {v1, v2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object v1

    invoke-static {}, Ljava/lang/System;->nanoTime()J

    move-result-wide v2

    invoke-virtual {v1, v2, v3}, Ljava/lang/StringBuilder;->append(J)Ljava/lang/StringBuilder;

    move-result-object v1

    invoke-virtual {v1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v1

    .line 212
    new-instance v2, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$5;

    invoke-direct {v2, v0, v1, p0, p1}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog$5;-><init>(Landroidx/activity/result/ActivityResultRegistry;Ljava/lang/String;Landroid/content/Context;Landroid/widget/EditText;)V

    .line 225
    new-instance p0, Landroidx/activity/result/contract/ActivityResultContracts$OpenDocument;

    invoke-direct {p0}, Landroidx/activity/result/contract/ActivityResultContracts$OpenDocument;-><init>()V

    .line 226
    invoke-virtual {v0, v1, p0, v2}, Landroidx/activity/result/ActivityResultRegistry;->register(Ljava/lang/String;Landroidx/activity/result/ActivityResultContract;Landroidx/activity/result/ActivityResultCallback;)Landroidx/activity/result/ActivityResultLauncher;

    move-result-object p0

    .line 227
    const-string p1, "*/*"

    filled-new-array {p1}, [Ljava/lang/String;

    move-result-object p1

    invoke-virtual {p0, p1}, Landroidx/activity/result/ActivityResultLauncher;->launch(Ljava/lang/Object;)V

    .line 228
    return-void
.end method

.method public static read(Landroid/content/Context;)Ljava/lang/String;
    .registers 3

    .line 57
    invoke-static {p0}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->confFile(Landroid/content/Context;)Ljava/io/File;

    move-result-object p0

    .line 58
    invoke-virtual {p0}, Ljava/io/File;->isFile()Z

    move-result v0

    const-string v1, ""

    if-nez v0, :cond_d

    return-object v1

    .line 59
    :cond_d
    :try_start_d
    new-instance v0, Ljava/io/FileInputStream;

    invoke-direct {v0, p0}, Ljava/io/FileInputStream;-><init>(Ljava/io/File;)V
    :try_end_12
    .catch Ljava/io/IOException; {:try_start_d .. :try_end_12} :catch_26
    .catch Ljava/lang/SecurityException; {:try_start_d .. :try_end_12} :catch_24

    .line 60
    :try_start_12
    invoke-static {v0}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->readStream(Ljava/io/InputStream;)Ljava/lang/String;

    move-result-object p0
    :try_end_16
    .catchall {:try_start_12 .. :try_end_16} :catchall_1a

    .line 61
    :try_start_16
    invoke-virtual {v0}, Ljava/io/FileInputStream;->close()V
    :try_end_19
    .catch Ljava/io/IOException; {:try_start_16 .. :try_end_19} :catch_26
    .catch Ljava/lang/SecurityException; {:try_start_16 .. :try_end_19} :catch_24

    .line 60
    return-object p0

    .line 59
    :catchall_1a
    move-exception p0

    :try_start_1b
    invoke-virtual {v0}, Ljava/io/FileInputStream;->close()V
    :try_end_1e
    .catchall {:try_start_1b .. :try_end_1e} :catchall_1f

    goto :goto_23

    :catchall_1f
    move-exception v0

    :try_start_20
    invoke-virtual {p0, v0}, Ljava/lang/Throwable;->addSuppressed(Ljava/lang/Throwable;)V

    :goto_23
    throw p0
    :try_end_24
    .catch Ljava/io/IOException; {:try_start_20 .. :try_end_24} :catch_26
    .catch Ljava/lang/SecurityException; {:try_start_20 .. :try_end_24} :catch_24

    .line 61
    :catch_24
    move-exception p0

    goto :goto_27

    :catch_26
    move-exception p0

    .line 62
    :goto_27
    return-object v1
.end method

.method private static readStream(Ljava/io/InputStream;)Ljava/lang/String;
    .registers 7
    .annotation system Ldalvik/annotation/Throws;
        value = {
            Ljava/io/IOException;
        }
    .end annotation

    .line 84
    new-instance v0, Ljava/io/ByteArrayOutputStream;

    invoke-direct {v0}, Ljava/io/ByteArrayOutputStream;-><init>()V

    .line 85
    const/16 v1, 0x2000

    new-array v2, v1, [B

    .line 86
    const/4 v3, 0x0

    move v4, v3

    .line 87
    :goto_b
    const/high16 v5, 0x10000

    if-ge v4, v5, :cond_1f

    sub-int/2addr v5, v4

    invoke-static {v1, v5}, Ljava/lang/Math;->min(II)I

    move-result v5

    invoke-virtual {p0, v2, v3, v5}, Ljava/io/InputStream;->read([BII)I

    move-result v5

    if-lez v5, :cond_1f

    .line 88
    invoke-virtual {v0, v2, v3, v5}, Ljava/io/ByteArrayOutputStream;->write([BII)V

    .line 89
    add-int/2addr v4, v5

    goto :goto_b

    .line 91
    :cond_1f
    new-instance p0, Ljava/lang/String;

    invoke-virtual {v0}, Ljava/io/ByteArrayOutputStream;->toByteArray()[B

    move-result-object v0

    sget-object v1, Ljava/nio/charset/StandardCharsets;->UTF_8:Ljava/nio/charset/Charset;

    invoke-direct {p0, v0, v1}, Ljava/lang/String;-><init>([BLjava/nio/charset/Charset;)V

    return-object p0
.end method

.method private static readUri(Landroid/content/Context;Landroid/net/Uri;)Ljava/lang/String;
    .registers 3

    .line 239
    const/4 v0, 0x0

    :try_start_1
    invoke-virtual {p0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object p0

    invoke-virtual {p0, p1}, Landroid/content/ContentResolver;->openInputStream(Landroid/net/Uri;)Ljava/io/InputStream;

    move-result-object p0
    :try_end_9
    .catch Ljava/io/IOException; {:try_start_1 .. :try_end_9} :catch_25
    .catch Ljava/lang/RuntimeException; {:try_start_1 .. :try_end_9} :catch_23

    .line 240
    if-nez p0, :cond_d

    move-object p1, v0

    goto :goto_11

    :cond_d
    :try_start_d
    invoke-static {p0}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->readStream(Ljava/io/InputStream;)Ljava/lang/String;

    move-result-object p1
    :try_end_11
    .catchall {:try_start_d .. :try_end_11} :catchall_17

    .line 241
    :goto_11
    if-eqz p0, :cond_16

    :try_start_13
    invoke-virtual {p0}, Ljava/io/InputStream;->close()V
    :try_end_16
    .catch Ljava/io/IOException; {:try_start_13 .. :try_end_16} :catch_25
    .catch Ljava/lang/RuntimeException; {:try_start_13 .. :try_end_16} :catch_23

    .line 240
    :cond_16
    return-object p1

    .line 239
    :catchall_17
    move-exception p1

    if-eqz p0, :cond_22

    :try_start_1a
    invoke-virtual {p0}, Ljava/io/InputStream;->close()V
    :try_end_1d
    .catchall {:try_start_1a .. :try_end_1d} :catchall_1e

    goto :goto_22

    :catchall_1e
    move-exception p0

    :try_start_1f
    invoke-virtual {p1, p0}, Ljava/lang/Throwable;->addSuppressed(Ljava/lang/Throwable;)V

    :cond_22
    :goto_22
    throw p1
    :try_end_23
    .catch Ljava/io/IOException; {:try_start_1f .. :try_end_23} :catch_25
    .catch Ljava/lang/RuntimeException; {:try_start_1f .. :try_end_23} :catch_23

    .line 241
    :catch_23
    move-exception p0

    goto :goto_26

    :catch_25
    move-exception p0

    .line 242
    :goto_26
    return-object v0
.end method

.method private static unwrap(Landroid/content/Context;)Landroid/app/Activity;
    .registers 2

    .line 231
    nop

    .line 232
    :goto_1
    instance-of v0, p0, Landroid/content/ContextWrapper;

    if-eqz v0, :cond_10

    instance-of v0, p0, Landroid/app/Activity;

    if-nez v0, :cond_10

    .line 233
    check-cast p0, Landroid/content/ContextWrapper;

    invoke-virtual {p0}, Landroid/content/ContextWrapper;->getBaseContext()Landroid/content/Context;

    move-result-object p0

    goto :goto_1

    .line 235
    :cond_10
    instance-of v0, p0, Landroid/app/Activity;

    if-eqz v0, :cond_17

    check-cast p0, Landroid/app/Activity;

    goto :goto_18

    :cond_17
    const/4 p0, 0x0

    :goto_18
    return-object p0
.end method

.method public static write(Landroid/content/Context;Ljava/lang/String;)Z
    .registers 5

    .line 67
    invoke-static {p0}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvConfDialog;->confFile(Landroid/content/Context;)Ljava/io/File;

    move-result-object p0

    .line 68
    invoke-virtual {p0}, Ljava/io/File;->getParentFile()Ljava/io/File;

    move-result-object v0

    .line 69
    const/4 v1, 0x0

    if-eqz v0, :cond_18

    invoke-virtual {v0}, Ljava/io/File;->isDirectory()Z

    move-result v2

    if-nez v2, :cond_18

    invoke-virtual {v0}, Ljava/io/File;->mkdirs()Z

    move-result v0

    if-nez v0, :cond_18

    return v1

    .line 70
    :cond_18
    :try_start_18
    new-instance v0, Ljava/io/FileOutputStream;

    invoke-direct {v0, p0}, Ljava/io/FileOutputStream;-><init>(Ljava/io/File;)V
    :try_end_1d
    .catch Ljava/io/IOException; {:try_start_18 .. :try_end_1d} :catch_38
    .catch Ljava/lang/SecurityException; {:try_start_18 .. :try_end_1d} :catch_36

    .line 71
    :try_start_1d
    sget-object p0, Ljava/nio/charset/StandardCharsets;->UTF_8:Ljava/nio/charset/Charset;

    invoke-virtual {p1, p0}, Ljava/lang/String;->getBytes(Ljava/nio/charset/Charset;)[B

    move-result-object p0

    invoke-virtual {v0, p0}, Ljava/io/FileOutputStream;->write([B)V
    :try_end_26
    .catchall {:try_start_1d .. :try_end_26} :catchall_2c

    .line 72
    nop

    .line 73
    :try_start_27
    invoke-virtual {v0}, Ljava/io/FileOutputStream;->close()V
    :try_end_2a
    .catch Ljava/io/IOException; {:try_start_27 .. :try_end_2a} :catch_38
    .catch Ljava/lang/SecurityException; {:try_start_27 .. :try_end_2a} :catch_36

    .line 72
    const/4 p0, 0x1

    return p0

    .line 70
    :catchall_2c
    move-exception p0

    :try_start_2d
    invoke-virtual {v0}, Ljava/io/FileOutputStream;->close()V
    :try_end_30
    .catchall {:try_start_2d .. :try_end_30} :catchall_31

    goto :goto_35

    :catchall_31
    move-exception p1

    :try_start_32
    invoke-virtual {p0, p1}, Ljava/lang/Throwable;->addSuppressed(Ljava/lang/Throwable;)V

    :goto_35
    throw p0
    :try_end_36
    .catch Ljava/io/IOException; {:try_start_32 .. :try_end_36} :catch_38
    .catch Ljava/lang/SecurityException; {:try_start_32 .. :try_end_36} :catch_36

    .line 73
    :catch_36
    move-exception p0

    goto :goto_39

    :catch_38
    move-exception p0

    .line 74
    :goto_39
    return v1
.end method
