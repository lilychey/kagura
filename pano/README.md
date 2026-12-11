# 360°写真の置き場所

ここに `<地点id>.jpg` という名前で 360°写真（横:縦 = 2:1 の正距円筒図法）を置くと、
アプリの「360°で見る」で自動的に使われます。写真がない地点はサンプル画像が出ます。

例: `pano/akagi.jpg`（赤城神社）, `pano/bishamon.jpg`（毘沙門天 善國寺）

推奨: 幅 4096px 前後、JPEG。大きすぎるとスマホで表示できないことがあります。

## 向きの合わせ方
- アプリ内: 写真を表示して、次の地点がある方向を正面にして「この向き＝次の地点」を押す（端末ごとに保存）。
- 公開版で固定したいとき: `index.html` の `PANO_FILES` に `akagi:{north:35}` のように書く
  （north = 写真の中央が北から何度右を向いているか）。

## 地点id一覧
- `iidabashi` 飯田橋駅西口テラス
- `daijingu` 東京大神宮
- `dori` 神楽坂通り（坂下）
- `shimakin` 志満金
- `kinozen` 紀の善
- `toshien` 陶柿園
- `sukeroku` 助六
- `rakuzan` 楽山
- `katsuno` かつのとうふ
- `atamiyu` 熱海湯
- `kaidan` 熱海湯階段（芸者小道）
- `kenban` 見番
- `shindo` 芸者新道
- `kakurenbo` かくれんぼ横丁
- `hyogo` 兵庫横丁
- `bishamon` 毘沙門天 善國寺
- `isuzu` 五十鈴
- `somaya` 相馬屋
- `tsukudo` 筑土八幡神社
- `ue` 神楽坂上
- `domyo` 道明
- `baikatei` 梅花亭
- `lakagu` la kagu・AKOMEYA
- `akagi` 赤城神社
- `park` あかぎ児童遊園・龍朋
- `yarai` 矢来能楽堂
