import discord, re
from discord.ui import View, Button, Select
from math import ceil

# --- UI作成 ---
# embed作成
def create_embed(title, description, color):
    embed = discord.Embed(title=title, description=description, color=color)
    return embed

# ボタン作成
def create_button(label, style, custom_id):
    button = Button(label=label, style=style, custom_id=custom_id)
    view = View()
    view.add_item(button)
    return view

# ドロップダウン作成
def create_select(placeholder, option, custom_id, label_prefix, distinction=1, page=0):
    # パラメータ設定
    view = View()
    max_per_page = 10
    total_pages = ceil(len(option) / max_per_page)
    start = page * max_per_page
    end = start + max_per_page
    current_option = option[start:end]
    
    # データの種類による分岐
    if distinction == 1:
        options = [discord.SelectOption(label=f"{label_prefix} {info.name}", value=info.id) for info in current_option]
    elif distinction == 2:
        options = [discord.SelectOption(label=f"{label_prefix} {info["title"]}", value=info["id"]) for info in current_option]
    
    # ドロップダウンの生成
    select = Select(
        placeholder=f"{placeholder} ({page+1}/{total_pages}ページ)", 
        options=options, 
        custom_id=f"{custom_id}"
        )
    view.add_item(select)  
    
    # 戻るボタン
    if "channel" not in custom_id:
        back_button = Button(
                label="↩ 戻る",
                style=discord.ButtonStyle.secondary,
                custom_id=f"back_{custom_id}"
            )
        view.add_item(back_button)
    
    # total_pagesが1よりも大きい時
    if total_pages > 1:
        prev_button = Button(
            label="◀ 前へ",
            style=discord.ButtonStyle.secondary,
            custom_id=f"page_process_prev_{custom_id}_{page}"
        )
        next_button = Button(
            label="▶ 次へ",
            style=discord.ButtonStyle.secondary,
            custom_id=f"page_process_next_{custom_id}_{page}"
        )
        
        # 最初のページと最後のページの時にボタンを使用不可にする
        # 最初のページは「最初」ボタンを使用不可
        if page == 0:
            prev_button.disabled = True
        # 最後のページは「次へ」ボタンを使用不可
        elif page == total_pages - 1:
            next_button.disabled = True
            
        # 各ボタンをviewに追加
        view.add_item(prev_button)
        view.add_item(next_button)
        
    return view

# --- ソート用関数 ---
def sort_date(folder):
    """フォルダ名から日付を抽出してソートキーにする"""
    title = folder["title"]
    
    m = re.match(r"(\d{4})[-_](\d{1,2})(?:[-_](\d{1,2}))?", title)
    if m:
        year, month, day = m.groups()
        return (int(year), int(month), int(day) if day else 0)
    # 日付がない場合は後ろにまわす
    return (9999, 99, 99)
        