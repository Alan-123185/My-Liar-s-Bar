# 骗子酒馆 (Liar's Bar)

一个多人联机的吹牛/质疑卡牌游戏。玩家轮流扣牌出牌，声称打出的是本轮指定牌，下家可以选择质疑。质疑失败的人对自己扣一次左轮，活到最后的人获胜。

- 后端：Python + FastAPI + WebSocket（服务器权威，房间与对局状态存于进程内存）
- 前端：Vue 3 + Vite + TypeScript

## 游戏规则

1. **盖牌出牌**：每回合打出 1 到 3 张牌，声称它们都是本轮指定牌（月亮 / 太阳 / 星星）。
2. **质疑上家**：不信就翻开上家刚打的牌。若牌面与声称不符，质疑成功；若相符，质疑失败。
3. **扣动扳机**：输的人对自己扣一次左轮。中弹则淘汰（生命值用左轮弹仓表示），存活则继续。
4. 存活到最后的一名玩家获胜。

其他约束：每回合限时 `TURN_TIMEOUT` 秒（默认 20，见 `config.py`），超时由后端自动替当前玩家出牌；房间 2-4 人，全员准备后由房主开始。

## 目录结构

```
├── main.py                  # 应用入口：FastAPI 实例、/ws、/login、/world 路由
├── config.py                # 全局配置：牌型常量、回合超时、玩家状态
├── request_schema.py        # 客户端 -> 服务端的请求模型
├── response_schama.py       # 服务端 -> 客户端的响应模型
├── tool.py                  # 工具：生成房间号、判断游戏结束
├── common/
│   ├── player.py            # 玩家模型
│   ├── playerManager.py     # 全局玩家表
│   ├── room.py              # 房间模型与对局逻辑（出牌、质疑、快照）
│   ├── pocker.py            # 牌与牌堆
│   ├── gun.py               # 左轮（生命值）
│   ├── result.py            # 判定结果
│   ├── exceptions.py        # 业务异常
│   └── exceptionHandlers.py # 异常处理器
├── server/
│   ├── server_game.py       # 消息分发：type -> 强类型请求对象 -> handler
│   ├── handlers.py          # handler 注册表
│   ├── handleFunction.py    # 各消息的处理逻辑
│   ├── connectionManager.py # 在线连接表（player_id -> WebSocket）
│   └── turnTimer.py         # 回合超时定时任务
├── frontend/                # Vue 3 前端（见下）
└── deploy/                  # 部署配置与文档（见下）
```

## 通信协议

前端通过 WebSocket 连接 `/ws?player_id=<id>`，收发 JSON 消息。每条消息形如：

```json
{ "type": "<消息类型>", "data": { ... } }
```

服务端按 `type` 分发给对应 handler（见 `server/server_game.py` 的 `REQUEST_TYPES` 与 `server/handleFunction.py` 的注册）。已有类型：

- 房间：`create_room` `join_room` `leave_room` `ready_game` `start_game`
- 对局：`play_cards` `challenge`
- 聊天：`chat`（房内） `world_chat`（世界频道）

登录流程：先 `POST /login`（`{ "player_id": "<昵称>" }`）创建玩家，再开 WebSocket。断线重连时，若玩家仍在房间内，后端会推一份 `snapshot` 全量快照供前端重建牌桌。

## 本地开发

### 后端

```bash
pip install -r requirements.txt
uvicorn main:app --host 127.0.0.1 --port 8000
```

后端监听 `127.0.0.1:8000`（WebSocket 端点 `/ws`）。

### 前端

```bash
cd frontend
npm install
npm run dev
```

`vite.config.ts` 已把 `/login`、`/world`、`/ws` 代理到 `127.0.0.1:8000`，本地开发前端访问 Vite 提供的地址即可，无需额外配置。

构建产物：

```bash
npm run build   # 输出到 frontend/dist
```

## 部署

线上采用 **Nginx + systemd**：

- 后端：`systemd` 常驻，`uvicorn` 监听 `127.0.0.1:8000`（**必须单进程**，房间状态在内存中）。
- 前端：构建产物由 Nginx 静态托管。
- Nginx 监听 80，反代 `/login`、`/world`、`/ws` 到后端。

配置文件见 `deploy/`：`nginx.conf`（站点配置）、`liars-bar.service`（systemd 单元）、`DEPLOY.md`（完整部署与更新步骤）。
