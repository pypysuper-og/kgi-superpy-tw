# 在 AWS EC2 部署 SuperPy 與 Linux 操作介面

適用於從 Windows 維護 Ubuntu 主機、在遠端桌面登入 SuperPy，或為雲端交易程式設計介面的人。若只需背景收資料，可跳過桌面與 RDP，保留安全管理通道、憑證和程序管理。

先決定這次要驗收到哪一步。建機、開放連線、移轉固定 IP、傳入個人憑證、登入券商與送撤委託各有獨立影響。只處理獲准的項目。先用離線資料驗證桌面與程式，登入測試不需要送單。

- [規劃與建立主機](#ec2)
- [限制連線並驗證主機](#network)
- [安裝 xrdp 與從 Windows 連入](#rdp)
- [排查空白畫面與圖示大小](#diagnostics)
- [安裝 SDK 與簽章元件](#runtime)
- [上傳 PFX、設定憑證與驗證登入](#certificate)
- [選擇前端技術及驗證程序退出](#desktop-ui)
- [停機、開機與固定 IP](#lifecycle)

<a id="ec2"></a>
## 規劃與建立主機

下列範例採 Ubuntu Server 24.04 LTS、x86-64、EBS 根磁碟。先核對 [凱基環境需求](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/prefix)、目標市場資格、測試服務的 IP 與時段限制，詳見 [Session](session.md)。雲端區域名稱不足以證明券商接受該出口 IP。選擇區域時也要考慮資料存放政策和實測延遲。

### 在 Windows PowerShell 確認身分

使用已登入且權限足夠的 AWS CLI v2 設定檔。以下各段沿用同一個 PowerShell 工作階段，把角括號欄位換成本機值。每次 AWS 命令失敗都先停下查明原因。Windows PowerShell 的原生命令失敗可能只改變 `$LASTEXITCODE`。

```powershell
$AwsProfile = '<profile>'
$Region = '<region>'
$Common = @('--profile', $AwsProfile, '--region', $Region, '--no-cli-pager')
aws @Common sts get-caller-identity
aws @Common ec2 describe-instances --query 'Reservations[].Instances[].[InstanceId,State.Name,ImageId,InstanceType,SubnetId,SecurityGroups[].GroupId]' --output table
```

先核對帳戶、區域與資源歸屬。參考舊機時只取必要的規格，不複製含金鑰、憑證、登入紀錄或自動交易服務的磁碟。已有主機就設定 `$InstanceId`，跳過建立步驟。

### 新建一台的範例

1. 在相同區域確認 [Canonical 的 Ubuntu 映像](https://documentation.ubuntu.com/aws/aws-how-to/instances/find-ubuntu-images/)、架構、金鑰對和子網。選用有足夠 CPU、記憶體及磁碟容納桌面和記錄的機型。
2. 準備專用 Security Group，預設不開入站，在下一節按需要加入規則。先確認子網可經受控路徑連外。公網直連另需公有 IPv4、通往 Internet Gateway 的路由和允許回程的網路 ACL。只有 NAT 出口的私有子網可用 VPN 或既有管理通道。
3. 以下使用已審核的 [Launch Template](https://docs.aws.amazon.com/cli/latest/reference/ec2/run-instances.html) 固定版本。檢查模板中的 AMI、機型、子網、網卡、公開 IP 設定、專用安全群組、金鑰對、加密 gp3 根磁碟、IMDSv2 必要、關機行為為 stop。檢查實例角色及 user data，避免帶入機密或開機自動登入券商。未有模板時，可先在 EC2 主控台依上述欄位建立。確認費用和授權後才執行。

```powershell
$TemplateId = '<template-id>'
$VersionNumber = '<numeric-version>'
$Template = "LaunchTemplateId=$TemplateId,Version=$VersionNumber"
aws @Common ec2 describe-launch-template-versions --launch-template-id $TemplateId --versions $VersionNumber --query 'LaunchTemplateVersions[].LaunchTemplateData.[ImageId,InstanceType,KeyName,NetworkInterfaces,SecurityGroupIds,MetadataOptions,BlockDeviceMappings,InstanceInitiatedShutdownBehavior]'
if ($LASTEXITCODE -ne 0) { throw '模板查詢失敗' }
```

核對模板內容後，另行執行建立命令。

```powershell
$RequestToken = [guid]::NewGuid().ToString()
$InstanceId = aws @Common ec2 run-instances --launch-template $Template --count 1 --client-token $RequestToken --query 'Instances[0].InstanceId' --output text
if ($LASTEXITCODE -ne 0 -or $InstanceId -notmatch '^i-[a-f0-9]+$') { throw '先查建機結果' }
aws @Common ec2 wait instance-running --instance-ids $InstanceId
aws @Common ec2 wait instance-status-ok --instance-ids $InstanceId
aws @Common ec2 describe-instances --instance-ids $InstanceId --query 'Reservations[].Instances[].[State.Name,PublicIpAddress,PrivateIpAddress,NetworkInterfaces[].NetworkInterfaceId,SecurityGroups[].GroupId]'
```

模板輸出只在管理端查閱。建立請求若逾時，保留原始 token、區域及參數，用 `describe-instances --filters "Name=client-token,Values=$RequestToken"` 查結果。先確認是否已建立，避免重跑整段產生第二台。

<a id="network"></a>
## 限制連線並驗證主機

| 路徑 | EC2 入站與主機防火牆 | Windows 連線目標 |
| --- | --- | --- |
| SSH 通道，建議優先 | 只允許管理端來源連 TCP 22。移除其他群組對外開放的 3389，保留本機回環連線 | SSH 轉送到遠端回環的 3389 |
| 直接 RDP | 另允許指定管理端來源連 TCP 3389 | 經核對的主機位址 |
| VPN | 僅允許所需的私網來源和連接埠 | 可路由的私有位址 |

檢查所有綁定的群組、IPv4 與 IPv6。安全群組允許規則會合併。以下以管理端實際公網出口 IPv4 單一位址為例，勿填 Windows 的區網 IP 或 EC2 的目的 IP。避免對全網開放 SSH 或 RDP。券商連線依官方要求允許必要出站，另確認 DNS、時間同步與套件來源。桌面內的 HTML 不需要公網 Web 連接埠。

```powershell
$GroupId = '<dedicated-security-group-id>'
$Source = '<client-egress-ipv4>/32'
aws @Common ec2 describe-security-group-rules --filters "Name=group-id,Values=$GroupId"
aws @Common ec2 authorize-security-group-ingress --group-id $GroupId --protocol tcp --port 22 --cidr $Source
# 僅直連 RDP 時另加
# aws @Common ec2 authorize-security-group-ingress --group-id $GroupId --protocol tcp --port 3389 --cidr $Source
```

只補缺少的規則，記下新增的 rule ID。若管理端出口改變，驗證新連線後用 `revoke-security-group-ingress --group-id $GroupId --security-group-rule-ids <rule-id>` 撤掉本次不再需要的規則。參考 [AWS 安全群組](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/creating-security-group.html)。

```powershell
$Server = '<verified-address-or-dns>'
$KeyFile = '<private-key-path>'
$Admin = "ubuntu@$Server"
Test-NetConnection $Server -Port 22
aws @Common ec2 get-console-output --instance-id $InstanceId --latest --query Output --output text | Select-String 'SSH HOST KEY FINGERPRINTS|SHA256:'
ssh -i $KeyFile -o "HostKeyAlias=$InstanceId" $Admin
```

第一次接受 SSH 主機金鑰前，比對 [EC2 主機指紋](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/connection-prereqs-general.html) 的演算法與 SHA-256。部分映像或機型沒有可用的最新主控台輸出，改從已驗證的管理通道查 `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub`。不要單憑同一路徑的掃描結果信任新金鑰。後續 SSH 和 SCP 沿用同一個實例別名及嚴格比對。指紋變動時先確認目標。

Ubuntu 上先檢查 `sudo ufw status verbose`。若要使用 [UFW](https://documentation.ubuntu.com/server/how-to/security/firewalls/)，先確認主機實際看見的 SSH 來源和現有服務需求，保留目前連線以及救援入口。以下只適用於預設拒絕入站、允許回環的專用主機。

```bash
source_cidr='<source-seen-by-host>/32'
sudo ufw allow from "$source_cidr" to any port 22 proto tcp
# 僅直連 RDP 時另加
# sudo ufw allow from "$source_cidr" to any port 3389 proto tcp
sudo ufw status numbered
```

要新啟用時先查 `sudo ufw show added`，確認規則後才 `sudo ufw enable`。在另一個視窗重新 SSH 成功再關掉原連線。若已有其他防火牆管理工具，沿用既有機制。

<a id="rdp"></a>
## 安裝 xrdp 與從 Windows 連入

管理員在 Ubuntu 安裝 XFCE、Xorg 後端、中文支援與完整圖示。套件可能自動啟動服務，先完成網路限制。

```bash
sudo apt-get update
sudo apt-get install -y --no-install-recommends \
  xfce4 xfce4-terminal xrdp xorgxrdp xserver-xorg xauth dbus-x11 \
  x11-xserver-utils fonts-noto-cjk elementary-xfce-icon-theme ssl-cert
sudo adduser xrdp ssl-cert
desktop_user='<desktop-user>'
sudo adduser "$desktop_user"
sudo -iu "$desktop_user"
```

只為新帳號執行 `adduser`，互動設定獨立強密碼。桌面用一般帳號，不需要開放 SSH 密碼登入。以下在該使用者的 shell 設定新桌面後回到管理員。

```bash
umask 077
if [ ! -e "$HOME/.xsession" ] && [ ! -L "$HOME/.xsession" ]; then
  printf '%s\n' '#!/bin/sh' 'exec startxfce4' > "$HOME/.xsession"
  chmod 700 "$HOME/.xsession"
fi
exit
```

確認既有 `.xsession` 內容相容。先備份設定，以主機上的 `man xrdp.ini`、`man sesman.ini` 為準。在 `/etc/xrdp/xrdp.ini` 的 `[Globals]` 檢查 `security_layer=tls`、`ssl_protocols=TLSv1.2,TLSv1.3` 及憑證和私鑰路徑。在 `/etc/xrdp/sesman.ini` 的 `[Security]` 設 `AllowRootLogin=false`。服務帳號必須可讀私鑰，切勿讓所有使用者可讀。新機未有使用者連線時套用。

```bash
sudo systemctl enable xrdp
sudo systemctl restart xrdp-sesman xrdp
systemctl is-active xrdp xrdp-sesman
sudo ss -ltnp 'sport = :3389'
sudo openssl x509 -in /etc/xrdp/cert.pem -noout -subject -dates -fingerprint -sha256
```

若設定不同，改查實際 TLS 憑證。Windows 使用 [mstsc](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/mstsc)，兩條路徑擇一。

```powershell
# SSH 通道，保持此視窗開啟
ssh -i $KeyFile -o "HostKeyAlias=$InstanceId" -o StrictHostKeyChecking=yes -o ExitOnForwardFailure=yes -N -L localhost:13389:localhost:3389 $Admin
```

```powershell
# 在第二個 PowerShell 視窗連入通道
mstsc /v:localhost:13389 /w:1440 /h:900
# 若已設定直接 RDP，可改在原管理視窗執行以下兩行
# Test-NetConnection $Server -Port 3389
# mstsc "/v:$Server" /w:1440 /h:900
```

在 Windows 檢視伺服器憑證，與管理通道取得的憑證用相同雜湊算法核對，若名稱或信任鏈有疑問先查清。保存 `.rdp` 時只保留連線與顯示設定，關閉不必要的磁碟與剪貼簿重新導向，避免保存密碼。xrdp 登入頁選 **Xorg**，輸入 Linux 桌面帳密。確認能看到面板、開啟終端機並輸入文字。

<a id="diagnostics"></a>
## 排查空白畫面與圖示大小

| 現象 | 先確認 | 下一步 |
| --- | --- | --- |
| TCP 不通 | 目標位址、來源 CIDR、安全群組、路由、UFW、服務監聽 | 通道模式也要確認 SSH 還在，且轉送到正確主機 |
| 明確登入失敗 | Linux 使用者、鍵盤配置、帳號狀態、PAM 訊息 | 先查驗證錯誤，避免連續嘗試造成鎖定 |
| 登入後單色空白 | 比對登入時間、display、Xorg、XFCE、使用者家目錄及剩餘磁碟 | 區分新桌面啟動失敗與舊連線未釋放 |
| 改過 IP 後重新連入仍空白 | 查舊 xrdp 連線是否仍佔用同一個桌面通道 | 先關已確認的舊客戶端再連，保留有工作的桌面 |

```bash
sudo journalctl -u xrdp -u xrdp-sesman --since '15 minutes ago' --no-pager
sudo tail -n 60 /var/log/xrdp.log /var/log/xrdp-sesman.log
sudo ss -ntopi 'sport = :3389'
sudo ss -xap | grep -E 'xrdp|chansrv'
loginctl list-sessions
```

日誌只在受控主機查看。若 sesman 已認證成功，檢查桌面使用者的 `~/.xorgxrdp.*.log` 和 `~/.xsession-errors`。若重複出現 `xrdp_mm_chansrv_connect` 失敗，按 PID、display、socket、登入時間與佇列核對。NAT 可能改寫來源埠。只有在確認舊連線已孤立且獲准中斷時才處理該連線。避免直接殺掉 Xorg、整批登出使用者或重開機。重連後用原有視窗及輸入回應確認復原。

圖示很小時，在 **XFCE 內的終端機** 檢查圖示主題和實際圖示檔案。尺寸設為 48 仍只出現小圖時，可能是主題缺少合適大小的資源。安裝完整主題後在「外觀 → 圖示」選可用的 elementary Xfce 主題，再執行以下命令。

```bash
xfconf-query -c xsettings -p /Net/IconThemeName
xfconf-query -c xfce4-desktop -p /desktop-icons/icon-size -n -t uint -s 48
xfdesktop --reload
```

<a id="runtime"></a>
## 安裝 SDK 與簽章元件

下例使用 Python 3.13 和 [kgisuperpy 2.1.5](https://pypi.org/project/kgisuperpy/2.1.5/#files)，假設已安裝 uv，在一般桌面使用者的專案目錄操作。保留系統 Python 給桌面套件。升級前核對 [官方異動說明](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/version)，並在目標主機另行驗證原生元件與憑證設定。

```bash
uname -m
timedatectl status
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python 'kgisuperpy==2.1.5'
uv pip check --python .venv/bin/python
.venv/bin/python -c 'import sys, importlib.metadata as m; print(sys.version, m.version("kgisuperpy"))'
```

新建環境使用空目錄，升級前保留原版本和相依套件清單。已安裝相容 Python 時也能使用 `python3.13 -m venv .venv` 和 `.venv/bin/python -m pip`。要量測延遲時查時鐘同步狀態，使用 chrony 時另查 `chronyc tracking` 與 `chronyc sources -v`。同一程序的耗時採單調時鐘，跨主機的時間戳另記時區和同步偏差。

由管理員從 [凱基 Linux 安裝說明](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/prefix) 取得相符架構的 `libCGCrypt.so` 和 `KGI_CGCrypt`。核對來源、官方提供的完整性資訊與檔案架構。官方 Ubuntu 範例使用 `/lib/x86_64-linux-gnu/`。下例採本機管理目錄，僅在動態載入器已包含 `/usr/local/lib`、且沒有既存衝突版本時使用。升級時先查現有路徑和相依程式，避免兩套同名函式庫。

```bash
file libCGCrypt.so KGI_CGCrypt
ldconfig -p | grep -F libCGCrypt
# 確定為新安裝後
sudo install -m 0755 libCGCrypt.so /usr/local/lib/libCGCrypt.so
sudo install -m 0755 KGI_CGCrypt /usr/local/bin/KGI_CGCrypt
sudo ldconfig
ldconfig -p | grep -F libCGCrypt
```

回到桌面帳號與專案目錄，查 `command -v KGI_CGCrypt`。只對已信任的 SDK 使用 `ldd`，例如 `find .venv -name tradecom_linux_bridge.so -exec ldd {} \;`。確認實際載入路徑，若有 `not found` 或找不到預期檔案，先核對 SDK 版本與架構。最後以 `.venv/bin/python -c 'import kgisuperpy'` 確認載入。套件版本、原生相依和登入能力分別驗證。

<a id="certificate"></a>
## 上傳 PFX、設定憑證與驗證登入

先確認登入環境。[測試環境](session.md#login)（`simulation=True`）須另向凱基取得測試帳密與測試憑證，不能沿用正式帳密或憑證。

### 安全傳入

僅傳輸獲授權的憑證。RDP 的 TLS 憑證保護遠端桌面連線，個人 PFX 則用於券商身分與簽章。兩者分開管理。不要將 PFX、密碼、衍生設定或 SDK 日誌放進 Git、映像、user data、命令列參數、聊天、截圖或發行檔。

以下假設桌面使用者已有核准的 SSH 公鑰登入，使用其專用金鑰，沿用已驗證的主機指紋。若只有管理員能 SSH，改採組織核准的私密檔案移交方式，將檔案設給正確的執行帳號，避免共用管理員私鑰或開啟密碼式 SSH。

```powershell
$Desktop = "<desktop-user>@$Server"
$DesktopKey = '<desktop-ssh-key-path>'
$Pfx = '<local-pfx-path>'
$Opts = @('-i', $DesktopKey, '-o', "HostKeyAlias=$InstanceId", '-o', 'StrictHostKeyChecking=yes')
$PrivateDir = ssh @Opts $Desktop 'umask 077 && mktemp -d "$HOME/.ca.XXXXXXXX"'
if ($LASTEXITCODE -ne 0 -or $PrivateDir -notmatch '^/home/[a-zA-Z0-9_-]+/\.ca\.[a-zA-Z0-9]{8}$') { throw '核對遠端家目錄' }
$RemoteFile = "$PrivateDir/client.pfx"
scp @Opts $Pfx "$($Desktop):$RemoteFile"
if ($LASTEXITCODE -ne 0) { throw '傳輸未確認' }
$Digest = ssh @Opts $Desktop "chmod 600 '$RemoteFile' && sha256sum '$RemoteFile'"
if ($LASTEXITCODE -ne 0 -or ($Digest -split '\s+')[0] -ne (Get-FileHash -LiteralPath $Pfx -Algorithm SHA256).Hash) { throw '檔案核對失敗' }
$RemoteFile
```

此範例限定一般 `/home` 帳號，每次建立新的私有目錄，傳輸後核對雜湊。遠端路徑只供本人在終端機使用。確認目錄權限 700、檔案 600 和擁有者正確。避免用 Windows PowerShell 的文字管線轉送二進位內容。控制快照與備份存取，在查明工具是否仍需原檔前保留受保護的 PFX。

### 在執行 SDK 的帳號下設定

1. 用遠端桌面的終端機確認 `id -un`、`echo "$HOME"`、`date -u` 與 `tty`。應與日後啟動程式的使用者和家目錄一致。不要用 sudo 匯入。
2. 如需先驗證密碼與效期，在沒有錄影或記錄輸入的私密終端執行下例。互動輸入密碼，檢查輸出和兩個指令的成功狀態，將 UTC 時間與生效、到期日比較。不要匯出私鑰。
3. 依該版憑證工具說明檢查是否已有設定。已有可用設定時保留，變更前確認替換範圍及復原方式。新設定才執行 `genDat`。

```bash
pfx='<absolute-remote-path>'
set -o pipefail
openssl pkcs12 -in "$pfx" -clcerts -nokeys | openssl x509 -noout -dates
```

```bash
cd "$HOME" || exit 1
umask 077
KGI_CGCrypt genDat
```

依提示輸入 PFX 絕對路徑、憑證對應身分識別值與 PFX 密碼。使用互動式 TTY，確保輸入隱藏，若會回顯密碼就停下。不要把密碼寫進腳本或以標準輸入管線模擬打字。若做 GUI 包裝，使用受控的本機終端或 PTY，處理提示、關閉回顯、限制等待並在不明結果時停止重寫。

先核對該版工具支援的指令和輸出格式。

| 核對項目 | 成功依據 | 不能據此推斷的事 |
| --- | --- | --- |
| PFX | 可解密且憑證仍在有效期內 | 身分符合、未撤銷、API 已開通 |
| 設定寫入 | 工具明確回報 `CGSetCertConfig [0]`，`$HOME/<識別值>.dat` 是本人擁有、非空、非符號連結的私有檔案，權限 600 | 券商已接受登入 |
| 設定讀回 | 支援 `checkDat` 的版本依工具說明在私密環境核對對應識別值，須得到明確存在的結果 | 僅看退出碼 0，或只搜尋 `exist` 會把 `not exist` 誤判成成功 |

支援的版本可用 `KGI_CGCrypt checkDat <憑證帳號>` 查詢。識別值會成為程序參數，先確認程序清單、稽核和歷史紀錄的隱私要求。輸出只保留去識別化的查核狀態。

<a id="linux-ca-errors"></a>

### Linux 憑證設定或簽章失敗

按實際失敗的工具和階段判讀，不能單靠號碼斷定原因。

- **`genDat` 或 `CGSetCertConfig` 顯示 5005**　從執行工具的主機或容器查 PFX 的絕對路徑、掛載、讀取權限、互動式終端及提示順序。主機看得到的檔案，容器內可能不存在。先以唯讀檢查區分檔案不可用與輸入方式不符。
- **簽章階段顯示 5902**　比對建立設定與執行 SDK 的使用者、`HOME`、憑證識別及設定檔路徑。檢查服務、排程或容器中的實際執行身分能否讀到正確設定。若支援 `checkDat`，解析明確的存在或不存在訊息，退出碼 0 不能單獨證明成功。

先修正已確認的啟動或路徑問題，用同一執行身分重新核對。設定可讀、簽章成功和登入成功分別驗證。沒有替換授權時保留現有檔案，不重跑匯入。

### 券商端啟用與帳號核對

先確認已申請適用市場、完成必要簽署與 API 開通。依 [登入及官方 CA 成功訊息](session.md#official-production-and-ca-login-confirmation) 明確選擇環境，在獲准後才由本人輸入登入資料。模擬環境不可用時停止，禁止自動切到正式。正式登入要看登入成功、CA 驗證通過和 API 初始化完成。缺少其中一項就標出未確認的步驟。

台股可提供獨立的「登入與選帳號」模式。透過 `api.show_account()` 列出符合身分且 `account_flag` 為「證券」的選項，在私有介面顯示遮罩帳號。由使用者選擇，再呼叫 `api.set_Account(account)` 並以 `api.login_info()` 核對「證券」下的帳號及券商。處理初始化與補檔回報，完成後可登出。這條路徑不啟動行情、策略或交易循環。清單可讀不能代替 CA 驗證。其他市場見 [Session](session.md)。

<a id="desktop-ui"></a>
## 選擇前端技術及驗證程序退出

| 需求 | 可選方案 | 取捨 |
| --- | --- | --- |
| 少量輸入、按鈕與狀態文字 | Tkinter | 部署簡單，確認目標 Python 有 Tcl/Tk |
| 原生 Linux 表單與表格 | GTK 3 + PyGObject | 可使用 Ubuntu 套件，UI 更新回到 GTK 主執行緒 |
| 需要 HTML、CSS、JavaScript 與本機視窗 | GTK 3 + WebKitGTK | Python 能控制視窗生命週期，需管好內容來源、訊息橋接與 WebKit 子程序 |
| 已有 Rust 核心或需要跨平台發行 | Tauri | Linux 仍需核對 WebKitGTK 依賴，另管理 Rust 建置和命令權限 |

若已有 Python SDK，且只在 Ubuntu 桌面使用，可用 **GTK 3 建立視窗，WebKitGTK 顯示本機 HTML**。讓系統 Python 載入 GI，另一個使用專案虛擬環境的程序持有 SDK，避免把系統 Python 模組混進交易環境。介面選型本身無法保證低延遲。

```bash
sudo apt-get install -y python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-webkit2-4.1
```

以下為桌面離線探針，存成 `desktop_probe.py` 後從 XFCE 終端機執行 `/usr/bin/python3 desktop_probe.py`。它只顯示靜態頁面，不載入 SDK。可驗證桌面、中文字體、WebKit 和關窗返回終端機。

```python
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("WebKit2", "4.1")
from gi.repository import Gtk, WebKit2

window = Gtk.Window(title="離線介面測試")
window.set_default_size(800, 480)
view = WebKit2.WebView()
view.get_settings().set_enable_javascript(False)
view.load_html("<meta charset='utf-8'><h1>桌面已就緒</h1>", None)
window.add(view)
window.connect("destroy", Gtk.main_quit)
window.show_all()
Gtk.main()
```

### 接上背景工作後

- **畫面與回呼**。SDK 回呼先記錄時間和必要欄位。寫檔、統計與繪圖分開。用有界佇列並顯示積壓、漏錄與錯誤，畫面以低頻率刷新摘要。用 `GLib.idle_add` 或定時器把更新交回 GTK。分開比較開啟與關閉 UI 的量測結果。
- **資料與指令**。使用私有管線或權限受限的 Unix socket，固定訊息格式、長度和允許的動作。若使用 [WebKit 訊息橋接](https://webkitgtk.org/reference/webkit2gtk/2.42.5/class.UserContentManager.html)，僅載入受控本機內容，封鎖外部導覽、彈窗及非必要資源。後端再次檢查模式、帳號及權限。勿讓網頁執行任意 shell、讀取 PFX 或持久保存密碼。
- **關窗**。上例沒有背景程序。正式程式須在 GTK `delete-event` 攔截關閉，先拒絕新工作，非同步通知自己啟動的工作程序停止。依授權處理自身未完成委託並核對回報。遇到斷線或結果不明時顯示待核對項目，禁止自動補送。關閉本機程序無法證明券商端已無有效委託。
- **收尾**。停止訂閱、排空記錄、寫入最後狀態、登出，等待所屬子程序退出，最後才銷毀視窗。設有限等待，逾時顯示仍存活的程序與待處理項目，避免強制結束無關程序。若背景服務本來就獨立常駐，介面應明示關窗後哪些服務繼續執行。

用離線資料啟動一次，記下主程序及所屬子程序。測試正常關窗、寫檔中關窗、子程序無回應和 RDP 斷線重連。可用 `ps -o pid,ppid,stat,comm -u "$USER"` 比對前後狀態，另查記錄尾端、檔案鎖與第二次啟動。關閉 Windows RDP 用戶端通常只會中斷桌面連線，是否保留工作階段取決於伺服器政策。確認實際程序後再決定是否重啟。

<a id="lifecycle"></a>
## 停機、開機與固定 IP

### Elastic IP

若希望 Windows 設定檔跨停機沿用位址，可在核准費用後使用同區域可用的 [Elastic IP](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/elastic-ip-addresses-eip.html)。先查現有關聯與目標網卡、私有 IP、區域及 network border group。舊機停機後仍可能持有該地址。

```powershell
$Allocation = '<allocation-id>'
$Interface = '<target-network-interface-id>'
aws @Common ec2 describe-addresses --allocation-ids $Allocation
aws @Common ec2 describe-network-interfaces --network-interface-ids $Interface --query 'NetworkInterfaces[].[Attachment.InstanceId,PrivateIpAddress,Status]'
# 只在確認未綁定且目標為所選網卡的主要私有位址時執行
aws @Common ec2 associate-address --allocation-id $Allocation --network-interface-id $Interface --no-allow-reassociation
aws @Common ec2 describe-addresses --allocation-ids $Allocation
```

移轉已綁定的地址會影響原機和目標機的連線。先確認授權、記下原網卡和私有位址、保留另一條管理通道。確認要轉移才改用 [`--allow-reassociation`](https://docs.aws.amazon.com/cli/latest/reference/ec2/associate-address.html)。回讀關聯，更新 `$Server`、`$Admin`、`$Desktop` 和 RDP 目標，重新核對 SSH 與 RDP 指紋。必要時按原網卡與私有位址回復，再驗證。不要以停用主機金鑰檢查處理位址移轉。

### 分開執行停機與開機

停機前確認工作程序已結束、記錄落盤、未完成委託已核對且沒有其他使用者在操作。查明資料所在磁碟，實例儲存區的資料需先保存。確認目標實例與區域後，對 EBS 根磁碟主機執行一般停止。

```powershell
aws @Common ec2 stop-instances --instance-ids $InstanceId
aws @Common ec2 wait instance-stopped --instance-ids $InstanceId
aws @Common ec2 describe-instances --instance-ids $InstanceId --query 'Reservations[].Instances[].State.Name'
```

確認 `stopped`。若保留固定 IP，另查 `describe-addresses` 的關聯。保留的磁碟和公有 IPv4 仍可能計費。`terminate-instances` 可能刪除磁碟，不作日常關機使用。詳見 [EC2 停機與啟動](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/Stop_Start.html)。

下次需要時才開機，重新設定 PowerShell 變數並核對帳戶與實例。

```powershell
aws @Common ec2 start-instances --instance-ids $InstanceId
aws @Common ec2 wait instance-running --instance-ids $InstanceId
aws @Common ec2 wait instance-status-ok --instance-ids $InstanceId
aws @Common ec2 describe-instances --instance-ids $InstanceId --query 'Reservations[].Instances[].[State.Name,PublicIpAddress,PrivateIpAddress]'
```

自動分配的公有位址可能已改變。先確認來源規則、主機指紋、時間同步、磁碟空間、桌面服務及有無殘留工作。讀取上次結束狀態，從離線檢查開始。開機成功不會延續前次的交易授權。
