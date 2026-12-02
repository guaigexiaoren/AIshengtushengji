<div class="cover">
  <div class="cover-brand">亦欣 AI 生图工作台</div>
  <h1 class="cover-title">运营使用手册</h1>
  <p class="cover-subtitle">任务提交 · 提交记录 · 业务全流程</p>
  <div class="cover-meta">
    <p>适用对象：运营人员</p>
    <p>适用版本：2026 年 11 月版本（数据库结构 v14）</p>
    <p>更新日期：2026-11-23</p>
  </div>
  <div class="cover-note">
    本手册只讲运营每天要用的两个页面：<b>任务提交</b>和<b>提交记录</b>。<br>
    待分配、AI 生图由 AI 制作人员操作，手册里只说明它们如何影响你的任务。
  </div>
</div>

<h1 id="ch1">第 1 章　快速开始</h1>

<h2>1.1 登录</h2>

<p>双击桌面上的<b>亦欣 AI 生图工作台</b>，出现登录窗口后输入账号和密码。账号由管理员开通，忘记密码请联系管理员重置。</p>

<figure>
  <img src="screenshots/01-login.png" alt="登录窗口">
  <figcaption>图 1-1　登录窗口</figcaption>
</figure>

<p>如果管理员要求首次登录修改密码，系统会先弹出改密窗口，改完才能进入工作台。</p>

<h2>1.2 运营能看到哪些菜单</h2>

<p>运营账号默认只使用顶部两个菜单：</p>

<table>
  <thead><tr><th style="width:26%">菜单</th><th>用途</th></tr></thead>
  <tbody>
    <tr><td><b>任务提交</b></td><td>从共享盘扫描当天货号，勾选后提交成主任务。</td></tr>
    <tr><td><b>提交记录</b></td><td>查看自己提交的主任务、AI 成品，任务完成后确认上架。</td></tr>
  </tbody>
</table>

<div class="tip">
  <b>提示：</b>如果登录后看不到某个菜单，说明管理员没有给账号开放该权限，请联系管理员，不要借用别人的账号。
</div>

<h2>1.3 一分钟上手</h2>

<ol class="steps">
  <li>确认共享盘里当天目录已经建好：<code>内部项目\项目名\月.日\货号\衣服图、模特图</code>。</li>
  <li>打开<b>任务提交</b>，选择当前项目，确认“账号目录”是今天、日期识别正确。</li>
  <li>在“待创建货号”列表里勾选要提交的货号；每个货号单独选类型、填备注、决定是否加急。</li>
  <li>点右下角<b>创建所选任务</b>，确认后系统为每个货号生成一个主任务。</li>
  <li>之后在<b>提交记录</b>里跟踪进度；任务完成后点<b>确认上架</b>并填写商品链接。</li>
</ol>

<h2>1.4 运营和 AI 制作的分工</h2>

<table>
  <thead><tr><th style="width:18%">角色</th><th>负责什么</th><th>不负责什么</th></tr></thead>
  <tbody>
    <tr><td><b>运营</b></td><td>建共享盘目录、提交主任务、填写类型/备注/加急、确认上架。</td><td>领取任务、配对素材、生图、改图。</td></tr>
    <tr><td><b>AI 制作</b></td><td>在“待分配”领取主任务，在“AI生图”里配对、提交生成、处理失败重试。</td><td>修改运营提交的货号和上架信息。</td></tr>
    <tr><td><b>管理员</b></td><td>开通账号、分配项目、配置共享盘和加急额度。</td><td>日常不代替运营提交任务。</td></tr>
  </tbody>
</table>

<h1 id="ch2">第 2 章　业务全流程</h1>

<h2>2.1 一张图看懂</h2>

<div class="flow">
  <div class="flow-step">
    <div class="flow-num">1</div>
    <div class="flow-main"><b>运营准备共享盘素材</b><span>在当天日期目录下，为每个货号准备“衣服图”和“模特图”。</span></div>
    <div class="flow-role">运营</div>
  </div>
  <div class="flow-step">
    <div class="flow-num">2</div>
    <div class="flow-main"><b>运营提交主任务</b><span>任务提交页勾选货号，设置类型、备注、加急。一个货号 = 一个主任务，提交时还没有子任务。</span></div>
    <div class="flow-role">运营</div>
  </div>
  <div class="flow-step">
    <div class="flow-num">3</div>
    <div class="flow-main"><b>AI 领取主任务</b><span>AI 在“待分配”按主任务领取，主任务归该制作人员。</span></div>
    <div class="flow-role">AI 制作</div>
  </div>
  <div class="flow-step">
    <div class="flow-num">4</div>
    <div class="flow-main"><b>AI 配对并生图</b><span>AI 在“AI生图”载入该主任务的全部衣服和模特，按配对提交生成；每个配对才生成一个子任务。</span></div>
    <div class="flow-role">AI 制作</div>
  </div>
  <div class="flow-step">
    <div class="flow-num">5</div>
    <div class="flow-main"><b>主任务完成</b><span>所有子任务完成，或 AI 标记“本主任务不做图”后，主任务自动完成。</span></div>
    <div class="flow-role">系统</div>
  </div>
  <div class="flow-step">
    <div class="flow-num">6</div>
    <div class="flow-main"><b>运营确认上架</b><span>运营在“提交记录”查看共享盘 AI 成品，确认上架并填写完整商品链接。</span></div>
    <div class="flow-role">运营</div>
  </div>
</div>

<h2>2.2 运营在每个环节做什么</h2>

<table>
  <thead><tr><th style="width:16%">环节</th><th>运营要做</th><th>运营不要做</th></tr></thead>
  <tbody>
    <tr><td>准备素材</td><td>目录名、货号、图片文件名尽量规范；衣服图和模特图分开放。</td><td>不要把旧图、备份图混进正式目录。</td></tr>
    <tr><td>提交任务</td><td>逐个货号确认类型、备注、加急；提交前核对数量和图片。</td><td>不要重复提交同一个货号；提交后不要改共享盘目录名。</td></tr>
    <tr><td>等待制作</td><td>在提交记录里查看“任务状态”和“子任务（作图中）”。</td><td>不要反复催同一任务，也不要自己去 AI 页面操作。</td></tr>
    <tr><td>确认上架</td><td>主任务完成后检查 AI 成品，确认无误后填写完整链接。</td><td>不要在任务未完成时要求上架；不要把链接填成短链以外的临时地址。</td></tr>
  </tbody>
</table>

<h2>2.3 主任务状态说明</h2>

<table>
  <thead><tr><th style="width:18%">状态</th><th>含义</th><th style="width:30%">运营要关注什么</th></tr></thead>
  <tbody>
    <tr><td><span class="badge badge-gray">已提交</span></td><td>主任务已创建，还没有 AI 领取。</td><td>耐心等待；确认货号、类型、备注没有填错。</td></tr>
    <tr><td><span class="badge badge-blue">制作中</span></td><td>已有 AI 领取并开始制作。</td><td>可查看子任务进度，但不要再修改该主任务。</td></tr>
    <tr><td><span class="badge badge-blue">待审核</span></td><td>保留状态；当前版本生图成功后子任务自动完成，通常不会长时间停留在这里。</td><td>如出现，联系管理员确认。</td></tr>
    <tr><td><span class="badge badge-green">已完成</span></td><td>全部子任务完成，或 AI 标记了无需制作。</td><td>查看 AI 成品，准备确认上架。</td></tr>
    <tr><td><span class="badge badge-gray">无需制作</span></td><td>AI 判断这个主任务不需要做图，主动跳过。</td><td>如需重新做图，联系管理员处理。</td></tr>
    <tr><td><span class="badge badge-red">已取消</span></td><td>主任务已被取消。</td><td>确认是否还需要，需要就重新提交。</td></tr>
  </tbody>
</table>

<h2>2.4 术语表（先认识这几个词）</h2>

<table>
  <thead><tr><th style="width:20%">术语</th><th>白话解释</th></tr></thead>
  <tbody>
    <tr><td><b>主任务</b></td><td>一个货号的一次提交。一个货号只对应一个主任务，提交记录里看到的就是它。</td></tr>
    <tr><td><b>子任务</b></td><td>AI 配好“哪几张衣服配哪个模特”后，每一组配对生成一个子任务，用来生图。</td></tr>
    <tr><td><b>配对</b></td><td>决定“哪些衣服图 + 哪张模特图”一起生成一张图。</td></tr>
    <tr><td><b>轮次</b></td><td>一次生成请求。失败后可以重试，每次重试算一个新轮次。</td></tr>
    <tr><td><b>AI 成品</b></td><td>保存在货号目录下 <code>AI成品</code> 文件夹里的最终图片。</td></tr>
    <tr><td><b>上架链接 ID</b></td><td>从商品链接里自动识别出的编号，用于和电商后台核对。</td></tr>
  </tbody>
</table>

<h1 id="ch3">第 3 章　任务提交</h1>

<h2>3.1 页面顶部：当前项目、账号目录、刷新</h2>

<figure class="figure-wide">
  <img src="screenshots/02-task-submit.png" alt="任务提交页面">
  <figcaption>图 3-1　任务提交页面（示例数据）</figcaption>
</figure>

<table>
  <thead><tr><th style="width:20%">位置</th><th>说明</th></tr></thead>
  <tbody>
    <tr><td>当前项目</td><td>管理员分配给你的项目，例如“内部项目 · 春季项目”。切换项目后目录会跟着切换。</td></tr>
    <tr><td>账号目录</td><td>当天要扫描的日期目录。系统默认定位到<code>项目根目录\月.日</code>，也可以点“选择目录”手动选。</td></tr>
    <tr><td>选择目录</td><td>手动选择日期目录；系统会自动切换到该目录所属的项目。</td></tr>
    <tr><td>刷新</td><td>共享盘新增或替换图片后，点刷新重新扫描。</td></tr>
    <tr><td>日期提示</td><td>“已识别任务日期：2026-11-23”表示目录名能被识别；显示橙色提示时说明目录末尾不是日期，任务会按今天计算。</td></tr>
  </tbody>
</table>

<div class="warn">
  <b>注意：</b>“账号目录”必须位于当前项目下面。如果提示“目录不属于当前项目”，先在上方切换项目，再重新选择目录。
</div>

<h2>3.2 共享盘目录规范与货号规则</h2>

<h3>目录层级</h3>

<pre><code>\\10.6.6.6\AI作图\内部项目\&lt;项目名称&gt;\&lt;月.日&gt;\&lt;货号&gt;\衣服图
\\10.6.6.6\AI作图\内部项目\&lt;项目名称&gt;\&lt;月.日&gt;\&lt;货号&gt;\模特图
\\10.6.6.6\AI作图\外部项目\&lt;项目名称&gt;\&lt;月.日&gt;\&lt;货号&gt;\衣服图
\\10.6.6.6\AI作图\外部项目\&lt;项目名称&gt;\&lt;月.日&gt;\&lt;货号&gt;\模特图</code></pre>

<ul>
  <li>日期目录支持：<code>11.10</code>、<code>2026.11.10</code>、<code>11-10</code>、<code>2026-11-10</code>、<code>20261110</code>。</li>
  <li>衣服图目录可以是 <code>衣服图</code>、<code>衣服</code>、<code>garment</code>。</li>
  <li>模特图目录可以是 <code>模特图</code>、<code>模特</code>、<code>model</code>，英文不区分大小写。</li>
  <li>递归扫描时会跳过 <code>备份</code>、<code>backup</code>、<code>副本</code>、<code>temp</code>、<code>tmp</code>、<code>临时</code>、<code>缓存</code> 以及以点开头的隐藏目录。</li>
  <li>只有“内部项目”校验货号格式；外部项目不校验，但目录规范建议保持一致。</li>
</ul>

<h3>货号怎么识别</h3>

<p>内部项目的货号由以下几段组成，识别到<b>第二个分隔字母</b>就停止，后面的字符全部忽略：</p>

<table class="code-table">
  <thead><tr><th>品牌</th><th>年份</th><th>季节</th><th>分隔字母</th><th>流水号</th><th>第二个分隔字母</th><th>后面全部忽略</th></tr></thead>
  <tbody>
    <tr><td>DV</td><td>26</td><td>3</td><td>q</td><td>25445</td><td>p</td><td>80723、-备注、颜色码等</td></tr>
  </tbody>
</table>

<p>季节代码：<b>1 春、2 夏、3 秋、4 冬</b>。因此 <code>DV263q25445p80723</code> 识别出的货号是 <code>DV263q25445p</code>。</p>

<div class="tip">
  <b>举例：</b><code>DV263q25445p80723</code>、<code>DV263q25445p8072</code>、<code>DV263q25445p80723-备注</code> 会被识别成同一个货号 <code>DV263q25445p</code>。如果同一天这几个目录同时存在，系统会标成“多个目录同货号”，两边都不能勾选，请只保留一个目录。
</div>

<h2>3.3 货号列表怎么看</h2>

<figure>
  <img src="screenshots/02b-task-submit-table.png" alt="待创建货号表格">
  <figcaption>图 3-2　待创建货号列表（示例数据）</figcaption>
</figure>

<table>
  <thead><tr><th style="width:22%">列</th><th>含义</th></tr></thead>
  <tbody>
    <tr><td>状态</td><td><b>可创建</b>：资料齐全；<b>需处理</b>：缺衣服图、重复货号或图片过多；<b>货号不符</b>：目录名不符合货号规则。</td></tr>
    <tr><td>勾选框</td><td>只有“可创建”的行才能勾选。表头的勾选框可以全选或取消全选。</td></tr>
    <tr><td>货号</td><td>系统识别出的货号（已截断到第二个分隔字母）。</td></tr>
    <tr><td>衣服图</td><td>该货号扫描到的衣服图数量。</td></tr>
    <tr><td>模特图</td><td>该货号扫描到的模特图数量。模特图为 0 也能提交，但 AI 生图时没有人物可配对。</td></tr>
    <tr><td>预计任务编码</td><td>提交后生成的编码格式：<code>账号姓名-货号-当日流水号</code>，流水号以实际创建结果为准。</td></tr>
    <tr><td>重复情况</td><td>“无重复”、“已有 N 个任务”（当天已提交过）或“多个目录同货号”。</td></tr>
  </tbody>
</table>

<p>列表上方会汇总：“共 N 个货号，可直接创建 M 个”。如果出现“货号格式不符，未识别（仅提示）”，说明目录名不合法，系统不会提交这些目录。</p>

<h2>3.4 每个货号单独设置：类型、备注、加急</h2>

<p>先在列表里选中一个货号，再在底部操作栏设置。设置只对<b>当前选中的货号</b>生效；切换到别的货号时，各货号会分别保留自己的设置。</p>

<figure>
  <img src="screenshots/03-task-submit-fields.png" alt="底部操作栏">
  <figcaption>图 3-3　底部操作栏：类型、备注、设为加急、创建按钮</figcaption>
</figure>

<table>
  <thead><tr><th style="width:16%">字段</th><th>怎么填</th></tr></thead>
  <tbody>
    <tr><td><b>类型</b></td><td><b>普通</b>或<b>买家秀</b>。买家秀会在提交记录里单独标识，也支持按类型筛选。</td></tr>
    <tr><td><b>备注</b></td><td>选填，写给 AI 制作的说明，例如“领口重点检查”“需要生活场景感”。AI 在 AI 生图页面会看到这段备注（浅黄底色提示）。</td></tr>
    <tr><td><b>设为加急</b></td><td>勾选后主任务进入加急队列，待分配页会置顶显示。加急额度按天计算，由管理员设置；额度不足时系统会阻止创建。</td></tr>
  </tbody>
</table>

<div class="warn">
  <b>加急额度：</b>系统按“今天新增的加急主任务”计算额度。如果提示“今日仅剩 N 个加急额度”，可以减少勾选或联系管理员调整额度。
</div>

<h2>3.5 勾选与创建</h2>

<ol class="steps">
  <li>勾选要提交的货号（可以多选）。</li>
  <li>逐个选中货号，确认类型、备注、加急。</li>
  <li>点右下角<b>创建所选任务</b>。</li>
  <li>系统弹出“确认创建 N 个总任务吗？”，点“是”。</li>
  <li>创建完成后提示“已处理 N 个总任务”，列表会刷新。</li>
</ol>

<div class="tip">
  <b>一个货号 = 一个主任务：</b>提交时只保存全部衣服图和模特图，<b>不会生成子任务</b>。子任务是 AI 在 AI 生图页面配对后才创建的，所以刚提交时提交记录里的“子任务（作图中）”会显示“未拆分”。
</div>

<p>如果当天已经提交过同一个货号，系统会弹出“发现重复货号”，可以选择覆盖或取消。只有主任务还处于“已提交”且没有被 AI 领取时才能覆盖；已被领取的任务不能覆盖，请联系管理员处理。</p>

<h2>3.6 常见提示与处理</h2>

<table>
  <thead><tr><th style="width:30%">提示</th><th>原因与处理</th></tr></thead>
  <tbody>
    <tr><td>货号不符</td><td>目录名不符合“品牌 2 位 + 年份 2 位 + 季节 1 位 + 分隔字母 + 流水号 + 第二个分隔字母”，例如把季节写成了 5–9。修改目录名后点刷新。</td></tr>
    <tr><td>多个目录同货号</td><td>同一天有多个目录截断后是同一个货号。只保留一个目录，其余改名或移走。</td></tr>
    <tr><td>需处理</td><td>缺衣服图、衣服图超过 13 张，或货号重复。鼠标停留在“状态”上可以看到具体原因。</td></tr>
    <tr><td>衣服图不能为空</td><td>该货号没有扫描到衣服图。补图到“衣服图”目录后刷新。</td></tr>
    <tr><td>单个模特任务最多 13 张衣服图</td><td>一个货号最多 13 张衣服图，超出的请拆分或删减。</td></tr>
    <tr><td>加急额度不足</td><td>今天可用的加急数量不够。减少加急勾选，或联系管理员调整额度。</td></tr>
    <tr><td>目录不属于当前项目</td><td>所选日期目录不在当前项目下。切换“当前项目”后重新选择目录。</td></tr>
    <tr><td>无法访问共享盘</td><td>共享盘未连接或没有权限。检查网络和共享盘映射后重试。</td></tr>
  </tbody>
</table>

<h2>3.7 素材预览与临时补图</h2>

<div class="danger">
  <b>重要：</b>这里的补图、移除和清空会直接改动共享盘对应货号目录里的文件（导入的图片会复制到“衣服图/模特图”目录）。操作前确认目录正确，避免误删或误加图片。
</div>

<figure class="figure-85">
  <img src="screenshots/02c-task-submit-preview.png" alt="素材预览">
  <figcaption>图 3-4　选中货号后查看衣服图和模特图</figcaption>
</figure>

<p>选中货号后，右侧会显示“衣服图”和“模特图”两个预览区，标题会显示张数。可以点击缩略图查看大图。</p>


<table>
  <thead><tr><th style="width:18%">按钮</th><th>作用</th></tr></thead>
  <tbody>
    <tr><td>选择文件夹</td><td>把一个文件夹里的图片批量导入当前货号。</td></tr>
    <tr><td>添加图片</td><td>选择一张或多张图片导入。</td></tr>
    <tr><td>移除所选</td><td>从当前货号中移除选中的图片。</td></tr>
    <tr><td>清空</td><td>清空当前货号的衣服图或模特图。</td></tr>
  </tbody>
</table>


<h1 id="ch4">第 4 章　提交记录</h1>

<h2>4.1 页面布局</h2>

<figure class="figure-wide figure-compact">
  <img src="screenshots/04-submission-list.png" alt="提交记录页面">
  <figcaption>图 4-1　提交记录页面：左边主任务列表，右边主任务信息和 AI 成品</figcaption>
</figure>

<p>页面分三块：</p>

<ul>
  <li><b>左上筛选和主任务列表</b>：只显示主任务，不显示子任务。</li>
  <li><b>右上主任务信息</b>：货号、项目、类型、运营、制作人员、状态、备注、上架信息等。</li>
  <li><b>右下 AI 成品</b>：直接读取该货号目录下 <code>AI成品</code> 文件夹的图片。</li>
</ul>

<figure>
  <img src="screenshots/04b-submission-table.png" alt="主任务列表局部">
  <figcaption>图 4-2　左侧主任务列表（局部放大）</figcaption>
</figure>

<figure>
  <img src="screenshots/04c-submission-panel.png" alt="主任务信息与 AI 成品">
  <figcaption>图 4-3　右侧主任务信息与 AI 成品（局部放大）</figcaption>
</figure>

<h2>4.2 筛选与快捷时间</h2>

<table>
  <thead><tr><th style="width:22%">筛选项</th><th>说明</th></tr></thead>
  <tbody>
    <tr><td>搜索框</td><td>可按任务编码、货号、项目名称、运营姓名或备注搜索。</td></tr>
    <tr><td>任务状态</td><td>全部状态、已提交、制作中、待审核、已完成、无需制作、已取消。</td></tr>
    <tr><td>上架状态</td><td>全部上架状态、未上架、已上架。</td></tr>
    <tr><td>类型</td><td>全部类型、普通、买家秀。</td></tr>
    <tr><td>提交时间</td><td>按提交时间筛选，见下方快捷范围。</td></tr>
    <tr><td>重置筛选</td><td>把搜索、任务状态、上架状态、类型、时间范围全部恢复为默认。</td></tr>
    <tr><td>刷新</td><td>重新读取最新任务状态和上架信息。</td></tr>
  </tbody>
</table>

<table>
  <thead><tr><th style="width:22%">快捷范围</th><th>实际范围</th></tr></thead>
  <tbody>
    <tr><td>全部</td><td>不限制提交时间。</td></tr>
    <tr><td>近实时</td><td>今天提交的任务。</td></tr>
    <tr><td>近 7 天</td><td>含今天在内的最近 7 个自然日。</td></tr>
    <tr><td>近 30 天</td><td>含今天在内的最近 30 个自然日。</td></tr>
    <tr><td>本周</td><td>本周一到今天。</td></tr>
    <tr><td>本月</td><td>本月 1 日到今天。</td></tr>
    <tr><td>自定义</td><td>选择“自定义”后出现开始日期和结束日期，可任选一端或两端。</td></tr>
  </tbody>
</table>

<h2>4.3 主任务列表各列含义</h2>

<p>列表只显示主任务。默认按提交时间从新到旧排列，点击带箭头的表头可以改变排序。</p>

<table>
  <thead><tr><th style="width:20%">列</th><th>含义</th></tr></thead>
  <tbody>
    <tr><td>任务编码</td><td>提交时自动生成，格式 <code>账号姓名-货号-流水号</code>。</td></tr>
    <tr><td>货号</td><td>系统识别出的货号。</td></tr>
    <tr><td>类型</td><td>普通或买家秀。</td></tr>
    <tr><td>运营</td><td>提交该主任务的人。</td></tr>
    <tr><td>制作人员</td><td>领取该主任务的 AI 人员；未领取显示“未分配”。</td></tr>
    <tr><td>任务状态</td><td>已提交、制作中、待审核、已完成、无需制作、已取消。</td></tr>
    <tr><td>子任务（作图中）</td><td>AI 配对后显示“已完成子任务数/子任务总数”，例如 <code>4/4</code>；还没配对时显示<b>未拆分</b>，这是正常现象。</td></tr>
    <tr><td>成品数</td><td>该主任务已产生的成品图数量。</td></tr>
    <tr><td>上架状态</td><td>未上架 / 已上架；买家秀任务显示<b>无需上架</b>。</td></tr>
    <tr><td>上架链接 ID</td><td>确认上架后，从链接里识别出的编号。</td></tr>
    <tr><td>提交时间</td><td>主任务创建时间。</td></tr>
    <tr><td>完成时间</td><td>主任务完成时间；未完成时为空。</td></tr>
  </tbody>
</table>

<h2>4.4 右侧主任务信息</h2>

<p>点选左侧任意一行后，右上角显示该主任务的详细信息：</p>

<table>
  <thead><tr><th style="width:22%">字段</th><th>说明</th></tr></thead>
  <tbody>
    <tr><td>货号</td><td>系统识别的货号。</td></tr>
    <tr><td>项目名称 / 项目类型</td><td>所属共享盘项目和内部/外部类型。</td></tr>
    <tr><td>任务类型</td><td>普通或买家秀。</td></tr>
    <tr><td>运营 / 制作人员</td><td>提交人和领取的 AI 人员。</td></tr>
    <tr><td>来源日期</td><td>共享盘日期目录对应的任务日期。</td></tr>
    <tr><td>共享盘路径</td><td>该主任务对应的货号目录（相对共享盘根目录）。</td></tr>
    <tr><td>备注</td><td>提交时填写的说明；没填显示“无备注”。</td></tr>
    <tr><td>上架状态 / 上架链接 / 上架链接 ID / 确认时间</td><td>上架信息；未上架时为空。</td></tr>
  </tbody>
</table>

<h2>4.5 AI 成品预览</h2>

<p>右下角“AI 成品”会扫描 <code>货号目录\AI成品</code> 文件夹：</p>

<ul>
  <li>标题括号里的数字是成品数量。</li>
  <li>点击缩略图查看大图；右上角显示图片尺寸。</li>
  <li>底部显示 AI 成品文件夹的完整路径。</li>
  <li>点<b>打开文件夹</b>可以直接在资源管理器中打开该目录。</li>
</ul>

<div class="tip">
  如果成品数为 0：可能是 AI 还没开始生成，或生成的图片不在 <code>AI成品</code> 目录。先确认“任务状态”和“制作人员”，再联系对应的 AI 人员。
</div>

<h2>4.6 确认上架</h2>

<p>主任务状态变成<b>已完成</b>后，右上角的<b>确认上架</b>按钮才可用。只有提交该任务的运营本人或管理员可以操作。</p>

<figure>
  <img src="screenshots/05-listing-dialog.png" alt="确认上架对话框">
  <figcaption>图 4-4　确认上架：填写完整链接，系统实时识别链接 ID</figcaption>
</figure>

<ol class="steps">
  <li>在提交记录中选中已完成的主任务。</li>
  <li>点右上角<b>确认上架</b>。</li>
  <li>粘贴完整商品链接。输入时“识别到的 ID”会实时更新。</li>
  <li>点<b>确认上架</b>。系统同时保存完整链接、识别出的 ID、确认时间和操作人。</li>
</ol>

<p>已经确认过的主任务，按钮会变成<b>修改上架信息</b>，再次点击可以改链接并重新识别 ID。</p>

<div class="tip">
  <b>买家秀：</b>任务类型为“买家秀”的主任务不需要上架。右上角不会显示“确认上架”按钮，上架状态直接显示<b>无需上架</b>，也不需要填写链接。
</div>

<h3>链接 ID 怎么识别</h3>

<ol>
  <li>优先读取链接里的常见查询参数，例如 <code>?id=845123456789</code>。</li>
  <li>如果没有参数，则读取路径中连续 6 位以上的数字。</li>
  <li>再没有，则取路径最后一段（去掉扩展名）。</li>
  <li>仍然识别不到时，提示“未识别到 ID，仍可保存链接”，完整链接照样会保存。</li>
</ol>

<div class="warn">
  <b>注意：</b>确认上架只记录信息，不会去电商后台真正上架商品。商品上架仍需在电商平台完成。
</div>

<h2>4.7 修改或取消已提交任务</h2>

<p>在提交记录中选中主任务后，右侧“主任务信息”下方会显示三个按钮：</p>

<table>
  <thead><tr><th style="width:18%">按钮</th><th>什么时候可以用</th><th>说明</th></tr></thead>
  <tbody>
    <tr><td><b>修改信息</b></td><td>任务未完成、未取消；本人或管理员</td><td>修改任务类型、备注和加急。AI 已领取后按钮会变成“修改备注/加急”，类型锁定。</td></tr>
    <tr><td><b>调整素材</b></td><td>任务已提交且还没有 AI 领取</td><td>跳到任务提交页，自动选中该货号；调整衣服图/模特图后点“创建所选任务”，选择“覆盖”。</td></tr>
    <tr><td><b>取消任务</b></td><td>任务未完成、未取消；本人或管理员</td><td>主任务变成“已取消”，停止后续制作；不会删除共享盘 AI 成品和历史记录。AI 已领取后只有管理员能取消。</td></tr>
  </tbody>
</table>

<div class="warn">
  <b>注意：</b>“取消任务”不会真正删除数据，也不会删除已经生成的图片。取消后如果要重新做，可以重新提交同一个货号。
</div>

<p>“调整素材”会覆盖原来未领取的任务：主任务编码保持不变，素材和子任务会重新生成。AI 一旦领取，素材和任务类型就不能再改，只能改备注和加急。</p>

<h1 id="ch5">第 5 章　常见问题</h1>

<h2>提交后为什么没有子任务？</h2>
<p>这是正常的。提交阶段一个货号只生成一个主任务，保存全部衣服图和模特图，不生成子任务。AI 在“AI生图”里配对并提交生成时，才会按配对创建子任务。列表里显示“未拆分”就表示还没配对。</p>

<h2>“子任务（作图中）”显示 4/4 是什么意思？</h2>
<p>分母是 AI 创建的配对数量，分子是已经完成的数量。例如 3 套衣服配 2 个模特，可能拆成 4 个子任务；全部完成时显示 4/4。</p>

<h2>AI 成品是空的怎么办？</h2>
<p>先看“任务状态”和“制作人员”。如果是“已提交”且“未分配”，说明还没有 AI 领取；如果是“制作中”，说明还在生成；如果已经“已完成”但 AI 成品为空，点“打开文件夹”确认目录，再联系制作人员或管理员。</p>

<h2>为什么“确认上架”按钮是灰的？</h2>
<p>只有同时满足两个条件才能点：主任务状态是<b>已完成</b>，并且你是提交人本人或管理员。鼠标停留在按钮上会显示具体原因。</p>

<h2>买家秀为什么没有“确认上架”按钮？</h2>
<p>买家秀不需要上架，系统会把上架状态显示为<b>无需上架</b>，并隐藏确认按钮。这是正常现象，不用处理。</p>

<h2>同一货号提示“多个目录同货号”怎么办？</h2>
<p>货号只识别到第二个分隔字母，几个目录前面的部分相同就会被视为同一个货号。系统为防止重复提交，会把它们都标成需处理。请只保留一个目录，其余改名或移走，然后点刷新。</p>

<h2>货号明明有，为什么显示“货号不符”？</h2>
<p>检查目录名的第 1–2 位品牌、第 3–4 位年份、第 5 位季节（只能是 1–4）、第 6 位分隔字母、后面的流水号，以及流水号后的第二个分隔字母。任何一段不符合规则都不会识别。</p>

<h2>加急额度用完怎么办？</h2>
<p>加急额度按天计算。可以先把不着急的货号改成普通，或者联系管理员调整当天额度。不要反复点击创建，额度不足时系统不会生成任务。</p>

<h2>提交后发现类型或备注填错了怎么办？</h2>
<p>如果主任务还是“已提交”且没有被领取，可以重新提交同一货号并在“发现重复货号”窗口选择覆盖。如果已经被领取，不能覆盖，请联系管理员说明情况。</p>

<h2>共享盘里的图片没有出现在列表里？</h2>
<p>依次检查：目录名是否是“衣服图/衣服/garment”和“模特图/模特/model”；图片格式是否是 PNG、JPG、JPEG、WEBP、BMP、TIF/TIFF；文件是否放在被跳过的目录（备份、backup、副本、temp、tmp、临时、缓存、隐藏目录）。改完点刷新。</p>

<h2>能把任务转给别的运营吗？</h2>
<p>当前版本不支持运营之间转单。提交人本人或管理员才能确认上架；需要换人时联系管理员处理。</p>

<h1 id="appendix">附录</h1>

<h2>A. 货号规则速查</h2>

<table class="code-table">
  <thead><tr><th>片段</th><th>示例</th><th>规则</th></tr></thead>
  <tbody>
    <tr><td>品牌</td><td>DV</td><td>2 位字母</td></tr>
    <tr><td>年份</td><td>26</td><td>2 位数字</td></tr>
    <tr><td>季节</td><td>3</td><td>1 春、2 夏、3 秋、4 冬</td></tr>
    <tr><td>分隔字母</td><td>q</td><td>1 位字母</td></tr>
    <tr><td>流水号</td><td>25445</td><td>数字</td></tr>
    <tr><td>第二个分隔字母</td><td>p</td><td>1 位字母，货号到此结束</td></tr>
  </tbody>
</table>

<h2>B. 共享盘目录速查</h2>

<pre><code>内部项目\项目名\月.日\货号\衣服图
内部项目\项目名\月.日\货号\模特图
外部项目\项目名\月.日\货号\衣服图
外部项目\项目名\月.日\货号\模特图
货号目录\AI成品\_r001_01_哈希.png</code></pre>

<h2>C. 术语表</h2>

<table>
  <thead><tr><th style="width:20%">术语</th><th>解释</th></tr></thead>
  <tbody>
    <tr><td>主任务</td><td>一个货号的一次提交。</td></tr>
    <tr><td>子任务</td><td>AI 配对后生成的一个生图任务。</td></tr>
    <tr><td>配对</td><td>衣服图和模特图的组合关系。</td></tr>
    <tr><td>轮次</td><td>一次生成请求，失败后可重试。</td></tr>
    <tr><td>AI 成品</td><td><code>AI成品</code> 目录里的最终图片。</td></tr>
    <tr><td>上架链接 ID</td><td>从商品链接自动识别出的编号。</td></tr>
    <tr><td>加急</td><td>主任务在待分配中置顶，按天限制额度。</td></tr>
    <tr><td>买家秀</td><td>任务类型之一，用于区分普通商品图和买家秀图片。</td></tr>
  </tbody>
</table>

<h2>D. 联系管理员时需要提供</h2>

<ul>
  <li>你的登录账号和姓名。</li>
  <li>出问题的主任务编码或货号。</li>
  <li>操作时间，以及界面上的完整提示文字。</li>
  <li>如果与文件有关，提供共享盘完整路径。</li>
  <li>有截图更好：把整个窗口截下来，不要只截一小块。</li>
</ul>

<div class="tip">
  <b>最后提醒：</b>共享盘目录和货号是整条流程的起点。目录规范、货号正确，后面的领取、配对、上架都会顺畅很多。
</div>
