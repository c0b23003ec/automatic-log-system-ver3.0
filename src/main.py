# --- ライブラリ・モジュールのimport ---
import discord
import yaml
import os
from ui import create_embed, create_button, create_select, sort_date
from discord.ext import commands
from datetime import timezone, timedelta
from dotenv import load_dotenv
from pydrive2.auth import GoogleAuth
from pydrive2.drive import GoogleDrive

# --- 設定 ---
PROJ_PATH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
dotenv_path = str(os.path.join(PROJ_PATH, "config", ".env"))
load_dotenv(dotenv_path)
TOKEN = os.getenv("TOKEN")
JST = timezone(timedelta(hours=9))
first_page = 0

intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)

# --- YAML読み込み ---
def load_yaml(yaml_file_path):
    with open(yaml_file_path, 'r', encoding="utf-8") as file:
        return yaml.safe_load(file)
    
yaml_file_path = os.path.join(PROJ_PATH, "config", "setting_local.yml")
setting = load_yaml(yaml_file_path)

GUILD_ID = setting["id"]["guild_id"]
CHANNEL_ID = setting["id"]["channel_id"]
PARENT_FOLDER_ID = setting["id"]["parent_folder_id"]

# --- Google Drive 認証 ---
gauth = GoogleAuth()
gauth.LoadClientConfigFile(os.path.join(PROJ_PATH, "config", "client_secrets.json"))
gauth.LocalWebserverAuth()
drive = GoogleDrive(gauth)

# --- Bot状態管理 ---
class BotState:
    def __init__(self):
        self.guild = None
        self.file_path = None
        self.selected_category = "未選択"
        self.selected_channel = "未選択"
        self.progress_message = None
        self.infomation = None
        self.prev_infomation = None
state = BotState()

# --- Bot起動時に起動する関数 ---
@bot.event
async def on_ready():
    print(f"✅ Botが起動しました: {bot.user} ({bot.user.id})")
    print(f"📡 Guild ID: {GUILD_ID}, Channel ID: {CHANNEL_ID}")
    page = first_page
    channel = bot.get_channel(CHANNEL_ID)
    view = create_button("開始 ✅", discord.ButtonStyle.success, f"category_select_{page}")
    embed = create_embed("Bot起動済み", "ログ取得を開始するにはボタンを押してください", color=0x2ecc71)
    state.progress_message = await channel.send(embed=embed, view=view)
    print("📩 開始メッセージを送信しました")

# --- interactionを受け取るたびに実行される関数 ---
@bot.event
async def on_interaction(interaction: discord.Interaction):    
    #指定したチャンネルでボタンかドロップダウンを押されていないときreturn
    if interaction.channel.id != CHANNEL_ID or interaction.type != discord.InteractionType.component:
        return
    
    # ここにdeferを集約
    if not interaction.response.is_done():
        await interaction.response.defer()

    custom_id = interaction.data.get("custom_id")
    
    print(f"\n====== on_interaction 開始（{custom_id}） ======")
    
    print(f"\n🧩 Interaction受信: {custom_id}（from {interaction.user}）")

    # 状態分岐
    if custom_id.startswith("back"):
        print("↩️ handle_back_process 呼び出し")
        await handle_back_process(interaction, custom_id)
    elif "page_process" in custom_id:
        print("📃 handle_page_process 呼び出し")
        await handle_page_process(interaction, custom_id)    
    elif "category_select" in custom_id:
        print("📂 handle_category_select 呼び出し")
        await handle_category_select(interaction, custom_id)
    elif "channel_select" in custom_id:
        print("📝 handle_channel_select 呼び出し")
        await handle_channel_select(interaction, custom_id)
    elif "folder_select" in custom_id:
        print("📁 handle_folder_select 呼び出し")
        await handle_folder_select(interaction, custom_id)
    elif "log_upload" in custom_id:
        print("☁️ handle_log_upload 呼び出し")
        await handle_log_upload(interaction)
        
    print("====== on_interaction 終了 ======\n")
        
# --- ハンドラ ---
# --- カテゴリーセレクト ---(infomation = カテゴリ一覧)
async def handle_category_select(interaction, custom_id):
    print("\n====== handle_category_select 開始 ======")
    
    page = int(custom_id.split("_")[-1])
    state.selected_category = "未選択"
    state.selected_channel = "未選択"
    state.infomation = interaction.guild.categories
    print(f"→ カテゴリ一覧: {[c.name for c in state.infomation]}")
    
    view = create_select("カテゴリーを選択してください", state.infomation, "channel_select_0", "📂", distinction=1, page=page)
    desc = f"〇現在の選択\n・カテゴリー : {state.selected_category}\n・チャンネル: {state.selected_channel}"
    embed = create_embed("カテゴリー選択 📂", desc, color=0x3498db)
    await state.progress_message.edit(embed=embed, view=view)
    print("====== handle_category_select 終了 ======")
    
# --- チャンネルセレクト ---(infomation = 選んだカテゴリ)
async def handle_channel_select(interaction, custom_id):
    print("\n====== handle_channel_select 開始 ======")
    page = int(custom_id.split("_")[-1])
    
    if "values" in interaction.data:
        state.prev_infomation = state.infomation
        state.infomation = int(interaction.data["values"][0])
        state.selected_category = interaction.guild.get_channel(state.infomation)
        print(f"→ 選択カテゴリ: {state.selected_category.name}")
    else:
        state.selected_channel = "未選択"
        print("⚠️ カテゴリ未選択")
    
    view = create_select("チャンネルを選択してください", state.selected_category.text_channels, "folder_select_0", "📝", distinction=1, page=page)
    desc = f"〇現在の選択\n・カテゴリー : {state.selected_category}\n・チャンネル : {state.selected_channel}"
    embed = create_embed("チャンネル選択 📝", desc, color=0xe67e22)
    await state.progress_message.edit(embed=embed, view=view)
    print("====== handle_channel_select 終了 ======\n")
    
# --- フォルダーセレクト ---(infomation = 選んだチャンネル)
async def handle_folder_select(interaction, custom_id):
    print("\n====== handle_folder_select 開始 ======")
    
    page = int(custom_id.split("_")[-1])
    
    if "values" in interaction.data:
        state.prev_infomation = state.infomation
        state.infomation = int(interaction.data["values"][0])
        print(f"→ チャンネルID: {state.infomation}")
        
    state.guild = interaction.guild
    state.selected_channel = interaction.guild.get_channel(state.infomation)
    print(f"→ 選択チャンネル: {state.selected_channel.name}")

    if "page_process" not in custom_id:
        print("⌛ ログ取得中...")
        # 取得中表示
        embed = create_embed("ログ取得中 ⌛\n", f"{state.selected_category.name} / {state.selected_channel.name} のログを取得しています…", color=0xf1c40f)
        await state.progress_message.edit(embed=embed, view=None)

        log = []
        # ヘッダーの作成
        log.append("=" * 62)
        log.append(f"Guild: {state.guild.name}")
        log.append(f"Channel: {state.selected_category.name} / {state.selected_channel.name}")
        log.append("=" * 62)
        log.append("")
        
        # 本文の作成
        async for message in state.selected_channel.history(limit=None, oldest_first=True):
            timestamp = message.created_at.astimezone(JST).strftime("%Y-%m-%d %H:%M")
            author = message.author.name
            content = message.content
            log.append(f"[{timestamp}] {author}")
            log.append(content)
            if message.reactions:
                reactions = " ".join([f"{reaction.emoji} × {reaction.count}" for reaction in message.reactions])
                log.append(f"{{REACTIONS}} {reactions}")
            log.append("")

            state.file_path = os.path.join(PROJ_PATH, "logs", f"{state.guild.name} - {state.selected_category.name} - {state.selected_channel.name}")
            with open(state.file_path, "w", encoding="utf-8") as file:
                file.write("\n".join(log))
        print("✅ ログ取得完了")

    # Google Drive フォルダ一覧
    print("📡 Google Driveフォルダ一覧を取得中...")
    folder_list = drive.ListFile({
        "q": f"'{PARENT_FOLDER_ID}' in parents and mimeType='application/vnd.google-apps.folder' and trashed=false",
        'orderBy': 'title'
    }).GetList()
    
    # 並び替え
    sorted_folder_list = sorted(folder_list, key=sort_date)
    print(f"→ フォルダ数: {len(sorted_folder_list)}")

    view = create_select("フォルダを選択してください", sorted_folder_list, "log_upload_0", "📂", distinction=2, page=page)
    embed = create_embed("フォルダを選択", "アップロード先のフォルダを選んでください", color=0x9b59b6)
    await state.progress_message.edit(view=view, embed=embed)
    
    print("====== handle_folder_select 終了 ======\n")
    
# --- ログアップロード ---
async def handle_log_upload(interaction):
    print("\n====== handle_log_upload 開始 ======")
    
    select_folder_id = interaction.data["values"][0]
    print(f"→ 選択フォルダID: {select_folder_id}")
    
    # アップロード中表示
    embed = create_embed("アップロード中 ⏳", "Google Driveにログをアップロードしています…", color=0xf1c40f)
    await state.progress_message.edit(embed=embed, view=None)
    print("📤 アップロード処理開始")
    
    # ログフォルダ作成
    select_folder_list = drive.ListFile({
        "q" : f"'{select_folder_id}' in parents and mimeType='application/vnd.google-apps.folder' and trashed=false",
        'orderBy' : 'title'
    }).GetList()

    # logフォルダの有無を確認
    # log_flag = 0 -->ログフォルダ無
    #            1 -->ログフォルダ有
     
    log_flag = 0
    for folder in select_folder_list:
        if folder["title"] == "ログ":
            log_flag = 1
    print(f"→ ログフォルダ存在: {bool(log_flag)}")

    if log_flag == 0:
        log_folder = drive.CreateFile({
            "title" : "ログ",
            "mimeType" : "application/vnd.google-apps.folder",
            "parents" : [{"id" : select_folder_id}]
        })
        log_folder.Upload()
        print("📁 新規ログフォルダを作成しました")
    
    # logのアップロード
    select_folder_list = drive.ListFile({
        "q" : f"'{select_folder_id}' in parents and mimeType='application/vnd.google-apps.folder' and trashed=false",
        'orderBy' : 'title'
    }).GetList()

    for folder in select_folder_list:
        if folder["title"] == "ログ":
            log_folder_id = folder["id"]
    print(f"→ アップロード先ID: {log_folder_id}")

    upload_file = drive.CreateFile({
        "title" : f"{state.guild.name} - {state.selected_category.name} - {state.selected_channel.name}.txt",
        "parents" : [{'id' : log_folder_id}]})
    upload_file.SetContentFile(state.file_path)
    upload_file.Upload()
    print("✅ ログファイルをアップロードしました")
    
    view = create_button("開始 ✅", discord.ButtonStyle.success, "category_select_0")
    embed = create_embed("アップロード完了 ☁️✅", "ログ取得が完了しました。\n再度開始する場合はボタンを押してください。", color=0x2ecc71)
    await state.progress_message.edit(embed=embed, view=view)
    
    print("====== handle_log_upload 終了 ======")

# --- 戻る処理 ---
async def handle_back_process(interaction, custom_id):
    print("\n====== handle_back_process 開始 ======")
    
    if "folder_select" in custom_id:
        await handle_category_select(interaction, custom_id)
    elif "log_upload" in custom_id:
        await handle_channel_select(interaction, custom_id)
        
    print("====== handle_back_process 終了 ======\n")
        
#--- ページ処理 ---
async def handle_page_process(interaction, custom_id):
    print("\n====== handle_page_process 開始 ======")
    
    page = int(custom_id.split("_")[-1])
    
    # 前 or 次 ボタンの判別
    if "prev" in custom_id:
        next_page = page - 1
    else:
        next_page = page + 1

    if "channel_select" in custom_id:
        custom_id = f"page_process_category_select_{next_page}"
        print("→ ページ切替: カテゴリ")
        await handle_category_select(interaction, custom_id)
    elif "folder_select" in custom_id:
        custom_id = f"page_process_channel_select_{next_page}"
        print("→ ページ切替: チャンネル")
        await handle_channel_select(interaction, custom_id)
    elif "log_upload" in custom_id:
        custom_id = f"page_process_folder_select_{next_page}"
        print("→ ページ切替: フォルダ")
        await handle_folder_select(interaction, custom_id)
        
    print("====== handle_page_process 終了 ======\n")
    
bot.run(TOKEN)
