# 骗子酒馆 部署指南（阿里云学生机 · Ubuntu/Debian）

架构：Nginx 对外提供页面和接口，uvicorn 只监听本机 127.0.0.1:8000，由 systemd 常驻。

    用户浏览器 --HTTP(80)--> Nginx --静态文件--> /var/www/liars-bar
                              +-- /login、/ws --> uvicorn(127.0.0.1:8000) --> 内存房间状态

关键约束：房间/对局状态存在后端进程内存里，所以后端只能单进程，
绝不能用 --workers 或 gunicorn 多 worker，否则每个进程各有一份房间，玩家会互相找不到。

下面命令里出现的 <你的公网IP> 都换成阿里云控制台上那台机器的公网 IP。


## 0. 准备（阿里云控制台）

安全组放行端口：80（HTTP）。22（SSH）保持能登即可。

Ubuntu/Debian 用 apt；如果是 CentOS/阿里云 Linux，把 apt 换成 dnf，装包名换成
python3 python3-pip nginx，其余步骤基本一致。


## 1. 装依赖（服务器上执行）

    sudo apt update
    sudo apt install -y python3 python3-venv nginx
    python3 -V      # 需 >= 3.10

如果 python3 -V 低于 3.10，需要先装新版 Python，本指南默认你的系统 Python 够用。


## 2. 上传代码

把项目传到服务器 /opt/liars-bar。可以本地 scp，也可以在服务器 git clone。
不管哪种方式，最终目录结构必须是：

    /opt/liars-bar/
    ├── main.py
    ├── config.py
    ├── requirements.txt
    ├── common/
    ├── server/
    ├── deploy/
    └── ...

推荐在服务器上 git clone（后续更新方便）：

    git clone <你的仓库地址> /opt/liars-bar

或用 scp 从本地上传（注意别传 node_modules、dist、.venv，太慢也没用）：

    scp -r <本地项目路径> root@<你的公网IP>:/opt/liars-bar


## 3. 建虚拟环境、装 Python 依赖

    cd /opt/liars-bar
    python3 -m venv .venv
    .venv/bin/pip install -U pip
    .venv/bin/pip install -r requirements.txt


## 4. 构建前端并上传

前端必须有 Node 才能构建。推荐在本地构建，服务器就不用装 Node。
如果服务器也想构建，先装 Node 20+ 再执行同样的 npm 命令。

本地构建：

    cd frontend
    npm install          # 已装过可跳过
    npm run build        # 产出 frontend/dist/

把 dist 里的全部内容传到服务器的 /var/www/liars-bar：

    ssh root@<你的公网IP> "mkdir -p /var/www/liars-bar"
    scp -r frontend/dist/* root@<你的公网IP>:/var/www/liars-bar/

（在服务器上 git clone 的话，也可以构建好后直接从仓库目录拷贝：
 sudo cp -r /opt/liars-bar/frontend/dist/* /var/www/liars-bar/ ）


## 5. 配 systemd（后端常驻 + 开机自启）

    sudo cp /opt/liars-bar/deploy/liars-bar.service /etc/systemd/system/
    sudo systemctl daemon-reload
    sudo systemctl enable --now liars-bar
    sudo systemctl status liars-bar      # 应为 active (running)

看日志：

    sudo journalctl -u liars-bar -f

如果报错，常见原因是 .venv 路径不对或端口被占，先 `sudo journalctl -u liars-bar -n 50`
看最后 50 行。


## 6. 配 Nginx

先把配置里 server_name 的 SERVER_IP 改成你的公网 IP：

    sudo cp /opt/liars-bar/deploy/nginx.conf /etc/nginx/sites-available/liars-bar
    sudo nano /etc/nginx/sites-available/liars-bar

启用站点、去掉默认站点（默认站点会抢 80 端口）：

    sudo ln -s /etc/nginx/sites-available/liars-bar /etc/nginx/sites-enabled/
    sudo rm -f /etc/nginx/sites-enabled/default
    sudo nginx -t                 # 测试配置，必须 OK
    sudo systemctl reload nginx


## 7. 验证

浏览器打开 http://<你的公网IP>/ ，应看到骗子酒馆大厅。

用两个浏览器窗口（或一台电脑 + 一部手机）分别输不同昵称，一个创建房间拿到 6 位房间号，
另一个加入、双方准备、开始游戏，能出牌、能质疑、能扣扳机，就成功了。

排查：
- 页面打不开 -> 检查安全组 80 端口、nginx -t、systemctl status nginx
- 页面能开、点创建没反应 -> 后端没起来或 /login 反代不对，看 systemctl status liars-bar
- 能连上但一刷新就断/对局中途掉 -> /ws 反代缺 Upgrade 头或超时太短，检查 nginx.conf 的 /ws 段


## 8. 以后更新代码

    cd /opt/liars-bar
    git pull
    .venv/bin/pip install -r requirements.txt    # 依赖有变才需要
    sudo systemctl restart liars-bar

前端有改动则本地重新 npm run build，再覆盖 /var/www/liars-bar，然后
sudo systemctl reload nginx（其实静态文件是直接读的，通常不用 reload）。

注意：每次 restart 后端，内存里的房间和对局都会清空，正在玩的局会断。学生机自用一般无所谓。


## 9. 之后想接域名和 HTTPS（可选）

1. 域名解析到这台机器公网 IP。
2. nginx.conf 里 server_name 改成域名。
3. 用 certbot 一键配证书：

    sudo apt install -y certbot python3-certbot-nginx
    sudo certbot --nginx -d 你的域名

certbot 会自动改 nginx 配置加 443 和证书。前端代码已经会根据页面是 http/https
自动选 ws/wss，不用改前端。
