# Discordログ自動保存システム(ver3.0)

## 概要
このシステムは指定したDiscordのカテゴリー・チャンネルのログを取得し、指定したGoogle Driveのフォルダに「ログフォルダ」を作成し、取得したログをそのフォルダにアップロードするシステム（すでにログフォルダが存在する場合は、そのログフォルダにログをアップロードする)。  
本バージョンでは、従来のCLI操作から、Discord上のボタンやドロップダウンを用いた直感的な操作に対応。ユーザーはBotが送信する操作パネルを使って、チャンネルや保存先フォルダを選択し、ログの取得・アップロードを行える。さらに選択肢が多い場合に備えてページ切り替え機能を追加し、選択ミス時に前の状態へ戻れる「戻る」ボタンを実装した。

## 使用技術
- Python3.12以上（Python3.9以上推奨？）
- discord.py : Discord APIを利用するためのライブラリ
- PyDrive2 : Google Drive APIを利用してファイルをアップロード
- python-dotenv : 環境変数の管理

## 特徴
- 直感的な操作：Discord上のボタン・ドロップダウンでチャンネルやフォルダを選択可能
- 見やすいEmbed表示：操作状況や結果をEmbedで表示し、視認性を向上
- Google Drive自動アップロード：取得したログを指定フォルダに自動保存


## 事前準備
①　Discord Botの作成  
Bot作成について、次のページを参考にした ⇓  
<ins><https://note.com/kiyo_ai_note/n/ne169c3dcaf4e>  

<br>

②  `.env`・`setting.yml`ファイルを作成し、Discord Botのトークンやその他IDを設定  
・&ensp;.envファイル&ensp;(Botトークンを記載)  
```
TOKEN=DiscordBotのトークン
```  
・&ensp;setting.ymlファイル&ensp;(サーバー・チャンネル・フォルダIDを記載)  
```
guild_id: DiscordのサーバーID  
channel_id: Botを動かすチャンネルID 
parent_folder_id: Google Driveの親フォルダID 
```

<br>

③  必要なライブラリのインストール  
&ensp;&ensp;必要なライブラリをインストールするために以下のコマンドを実行する
```
pip install -r requirements.txt
```

<br>

④  Google Drive APIの認証設定  
&thinsp;・ Google Cloud Consoleでプロジェクトを作成  
&thinsp;・ Google Drive APIを有効化する   
&thinsp;・ 認証情報を作成し、client_secrets.jsonを生成しダウンロード  
&thinsp;・ client_secrets.jsonをconfigフォルダの中に配置  
認証について、このページを参考にしました ⇓  
<ins><https://note.com/kiyo_ai_note/n/ne169c3dcaf4e></ins>  

<br>

## 使用方法
- main.pyを実行する  
- Googleアカウントを選択して、アクセスリクエストを許可(続行)する。「The authentication flow has completed.」というメッセージが表示されたらOK。
- discordに送信されるメッセージにしたがってカテゴリーやチャンネル、フォルダを選ぶ

## 今後実現したいこと
### サーバー上で常時稼働させ、24時間いつでも使用できるようにする  
  - **目的**：Bot を常に起動状態にして、手動で起動する必要をなくす
  - **現状**：今回のコードはユーザー認証が必要なため、サーバーでの認証が不可。そのため24時間運用は未実現。
  - **将来的な方針**：Flask や Koyeb などのクラウド環境と連携し、サービスアカウントを使い認証も自動化することで常時運用を実現する