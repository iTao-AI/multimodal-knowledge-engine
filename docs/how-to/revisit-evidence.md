# 从两个字回到原页，再核对后来入库的例外

当前源码提供 `mke revisit`。在项目根目录使用本次构建的程序。
现有发行版也可能显示 0.1.7，先用 `.venv/bin/mke revisit --help` 检查实际入口。
无需模型或联网服务。

## 整张接回一份留条

用本次构建的程序运行 `mke revisit --help`，应能看到 `--note`。单条旧引文仍可直接打开。
整张留条可以带自己的话、空行和多处带出处的引文。无需删掉说明或逐条复制引用码。

### 在新库试一次夜场交接

下面使用社区影厅的合成 PDF。脚本先用字面查找取得三条引文，写成普通文本，再补入一张
周六通知，最后对照完整、断码、改字和收窄范围的结果。仅在全权可读的合成库使用
`--all-active`。从项目根目录运行，保留同一个终端的变量。

```sh
work=$(mktemp -d)
bin="$PWD/.venv/bin/mke"
room="$work/screening"
.venv/bin/python -I scripts/revisit_note_example.py --mke-bin "$bin" --work-dir "$room"
"$bin" --db "$room/screening.sqlite" revisit --all-active --listen --original-root "$room/forms"
```

1. 在临时网址将 `$room/note.txt` **整张**贴入「从笔记接着读」，按 Enter。来条里的
   「夜场照旧」只代表写这句话的人。总览按原顺序显示每处可回看的引文和前两个候选。
   候选是查找线索，点开看整页。从「查看全部」进入后可按「下一组」继续。
2. 第三处的第一个候选是遥控器说明。第二个候选不含「闭幕」，打开它，核对「仅限周六夜场」
   和「须保留至问答结束」。两页各自与入库时的文件核对。页上的勾、日期与适用范围仍要读者判断。
   点「返回留条」回到第三处。资料变动后按「按当前库重读」再选。
3. 分别改贴 `broken.txt`、`edited.txt`。中间截断时仍能从第三处找到问答页。
   第二句被改成可以堆放纸箱时，对照库里的「须留出通道」。即使完整的引用码可以打开，
   修改过的话仍有警示。只有引用码时只核对引用码对应的选文。
4. 打开第三处的问答页，点该页「加入留条」。默认加入显示的引文，也可以先在检索文本
   里划选一段。若命中的是标题，点「选正文」，再点实际需要的一句就会加入。
   多处依据会逐条显示将要带走的原话，误选可移除，长码在折叠区里。
   点「写给下一班」，写下「周六夜场等问答结束再关屏。周日需另核。」，
   核对将要发出的**完整文本**后再复制。写下的文字和主动选中的依据才会随新留条带走。
   直接「带出处复制」仍只复制一条。浏览器不允许复制时，手动复制已选中的文字。
5. 保存新留条。按 Ctrl+C，执行下列命令，再在新窗口重开这张留条。
   读者应能从「问答」看到后来补入的「加场」。请自行核对周日的适用条件。

```sh
"$bin" --db "$room/screening.sqlite" ingest "$room/forms/加场.pdf" --json
"$bin" --db "$room/screening.sqlite" revisit --all-active --listen --original-root "$room/forms"
```

在第 5 步之前，有本机 Node、Playwright、Chrome 时还可用另一终端运行
`node scripts/revisit_note_check.cjs "$room"`，其中 `room` 指向刚才的合成目录。
从标准输入给出临时网址，按 Enter 后按 Ctrl+D。脚本使用临时浏览器的手动复制框。

### 范围、留存与本地调用

一次最多 64 KiB UTF-8 文本、16 处，重复也计数。超限时整张拒绝，请沿完整引用分开。
按 `mke1.` 和标准出处行定位，标识和出处都消失的片段只能作为来条文字阅读。
「可回看」表示能按码读出存储选文，打开整页才会另外核对 PDF。缺页、拒绝访问或没有
匹配，都不能推出旧说法仍适用。只在允许的本机浏览器会话粘贴，原文会交给本机回环
阅读器处理。来条和草稿只在本页暂存，刷新会丢失，请自行保存要带走的文字。
关闭旧标签页，妥善管理剪贴板、笔记文件和浏览器历史。

```sh
"$bin" --db "$room/screening.sqlite" revisit --all-active --note - --json < "$room/note.txt"
```

部分授权使用重复的 `--source-id` 取代 `--all-active`。检查进程状态和
[逐处回执](../reference/cli.md#whole-note)。退出 3 时仍要读完整输出，逐项处理可回看的内容。
把自己另写的话和所选的非空 `note` 用两个换行连接，先预览，再交给获准读者。
现有单引文宿主不必改。整张接入需要新入口，不能把多条直接交给 `--reference`。

## 从两个字开始

先在已有锁定依赖的环境中准备一个新库。初始只导入甲件，其他文件留待第二次阅读。

```sh
uv sync --locked --offline
work=$(mktemp -d)
bin="$PWD/.venv/bin/mke"
db="$work/reading.sqlite"
forms="$work/forms"
.venv/bin/python -I scripts/revisit_example.py "$forms"
"$bin" --db "$db" ingest "$forms/甲/指引.pdf" --json
"$bin" --db "$db" revisit --all-active --listen --original-root "$forms"
```

1. 在本机浏览器打开终端给出的临时网址。在「字面查找」输入 **扫码**，按 Enter。
   整页图中勾在「按行办理」。图下或旁边的检索文字没有这只勾。
2. 按「带出处复制」，把这句话粘到普通笔记。也可以先在检索文本里划选一段再复制。
   如果浏览器不允许写入剪贴板，手动复制界面中已选中的笔记。Tab 可逐项移动，Enter 激活按钮。
3. 在原终端按 Ctrl+C 结束阅读器。在同一个终端执行下列命令。也可以保持网页打开，
   用另一个终端向同一库导入，随后重新打开引用。网页不会自动轮询。

```sh
"$bin" --db "$db" ingest "$forms/乙/指引.pdf" --json
"$bin" --db "$db" ingest "$forms/餐厅.pdf" --json
"$bin" --db "$db" ingest "$forms/补充.pdf" --json
"$bin" --db "$db" revisit --all-active --listen --original-root "$forms"
```

4. 在新窗口打开本次网址，把笔记原样粘入「从笔记接着读」，按 Enter。
   两份同名文件的页码和那行文字相同，原件摘要不同。对读页改勾「整组暂停」。
   试「标出画面差异」，再按一次恢复。只有同尺寸渲染且差异集中时才显示橙框。
   分辨率、对齐和阈值会影响结果。用加减号缩放，在窄屏上切换「引文页」和「对读页」。
5. 点开 **补充.pdf**。这页没写「扫码」，共用的文字是「恢复可租」。检查南仓、户外回场、
   检测台和仍照旧的范围。用「下一组」看其余候选。点「选另一页对读」固定引文，
   可以另外输入原词，例如「取餐」。点「返回命中」回到原选择。刷新会重新核对当前库。
6. 可继续导入丙件（仅改页脚）和改写件。页面有差异时仍要看具体位置。
   改写件可能没有共用片段。移走甲件或用乙件覆盖它再重开，旧文本仍可核对，
   旧图应显示不可用。用复制出来的新库重开旧笔记也会被拒绝。
   [离线 Viewer](view-compiled-library.md) 只显示当时导出的快照，无法看到补入的资料。

## 检查否定词有没有留下

另建一个空库，用同一脚本生成材料，先导入「通行.pdf」，搜「绿牌已」并复制，
再导入「南门.pdf」并重新打开笔记。右页高亮「可直接入场。」，
点击右侧「带出处复制」应得到「雨天的南门不可直接入场。」。把第二条笔记粘回去，
引文页应保留「不」。对读时条件可能出现在其他句子、表头或边注，始终以整页为准。

自动选句保留单次换行，遇句末标点或段落空行停止。超过 512 字时页面要求手动划选，
不会把截断预览写成引文。手动划选保留准确的起止点，请自行包含适用条件。
接口用 `quotation.text` 取得建议引文，`quotation` 为空时回到完整文字中选取。
`overlap` 只用于高亮。

### 纠正一条已经摘断的笔记

在南门的检索文本中故意只划选「可直接入场。」。复制后第一行应为
`【句中节选】…「可直接入场。」`。省略号在引号之外，标明该侧有未选的原话。
旧版未加标记的原样笔记也可重开。再次打开会并列显示节选和「雨天的南门不可直接入场。」，
「复制节选与出处」仍保留原选区与引用标识，「另复制完整原句」单独生成整句引用。
系统不会改写旧笔记，也不会自动把未选的文字带进剪贴板。每个文件分别与入库时核对，只说明该文件的身份。
超长上下文显示附近原文，需在完整检索文本中自行划选。

本机已有 Node、Playwright 与 Chrome 时，可在上述两份通行材料的合成库启动阅读器后，
用另一终端执行下列命令。先粘贴本次临时网址，按 Enter，再按 Ctrl+D。
脚本只在临时浏览器内读取这两个样本，强制走手动复制框，不写系统剪贴板。

```sh
node scripts/revisit_browser_check.cjs
```

### 节选和无关引文一起交接

用下面的命令单独建库。

~~~sh
work=$(mktemp -d)
bin="$PWD/.venv/bin/mke"
.venv/bin/python -I scripts/revisit_example.py "$work/forms"
for name in 南门 通行 餐厅 场务 临时安排; do
  "$bin" --db "$work/gate.sqlite" ingest "$work/forms/$name.pdf" --json
done
"$bin" --db "$work/gate.sqlite" revisit --all-active --listen --original-root "$work/forms"
~~~

1. 搜「南门不可」，在检索文本中只划「可直接入场。」并加入留条。再搜「取餐」加入一条。
   预览中第一处只含所选节选，原句不会自动随附。复制整张，在新窗口粘贴。
   总览第一处应同时显示节选和原句「雨天的南门不可直接入场。」。即使去掉旧笔记里的
   节选前缀，仍按已核对的原选区显示上下文。过长时显示「附近原文 · 已截取」。
2. 搜「东区散场」，打开场务页，点「查找共用片段」。临时安排页命中标题。
   在该页点「选正文」，点「仅限周六，座号卡暂交服务台。」直接加入。
   可再选一条。点「写给下一班」，逐条核对即将带走的原话，长码无需展开。
   只复制自己选中的内容。若无剪贴板权限，会自动展开并选中完整留条。
3. 在另一终端可运行 `node scripts/revisit_selection_check.cjs`，从标准输入给出临时网址，
   按 Enter 后按 Ctrl+D。该脚本使用上述五份合成件和手动复制框，包含窄屏复验。

## 换成自己的获准材料

用独立目录存放本次允许核对原件的 PDF。先用 `ingest` 逐份导入需查的文件，
如要保留历史画面，保留每版原件的原始字节，可分别放在不同子目录里。
文件名不会决定哪一份是旧版。只允许本机可信操作员使用。浏览器会收到所选页的
整页图像和完整文字，只有允许查看整页时才应启用。

```sh
"$bin" --db "$db" sources list --json
"$bin" --db "$db" revisit --source-id "$source" --source-id "$other" \
  --listen --original-root "$forms"
```

仅有全库目录权限的操作员才运行第一条。第二条的变量来自事先核准的来源清单。
可重复给出最多 128 个不同的 Source ID。只允许读库中某些条目时用
[Python 接口](../reference/contracts.md#quotation-comparison) 传入逐条授权的文本。
`--all-active` 允许读取库内所有当前来源，也包括后来发布的新来源。
两种模式均允许凭有效引用读取所选来源已经发布的历史引文页。
授权改变时结束会话，关闭旧标签页，以新范围启动。不要转发临时网址。

阅读器从授权目录核对 PDF，忽略软链接。每次最多检查 2,048 个目录项、16 层子目录、
256 MiB 数据，单文件最多 32 MiB。最长边按 1,800 像素渲染，PNG 上限 4 MiB。
缺失、字节不符、不可读或超限时只显示存储文字。时间戳只提供已存转写。
图形、未提取文字的页、未入库文件以及改写都可能漏掉。不得仅凭空结果判定没有例外。

笔记包含所选原文、来源、定位和 `mke1.` 引用。引用可解码出原查询、位置和证据 ID。
按原资料的敏感程度保管笔记、剪贴板和浏览器会话。阅读器不保存额外的原件或笔记副本，
退出时按 Ctrl+C，关闭标签页，需要时清除站点历史、剪贴板和自行保存的笔记。
数据库移动后引用将失效。回退到先前版本无需迁移，旧程序不能解析新引用。

## Agent 与复验

在上例的同一终端运行字面查找，把第一次命中的 `note` 写入自己的笔记即可复用。
如果已经补入其他资料，按摘要和页码选择命中，不能凭同名文件或结果顺序猜测。

```sh
"$bin" --db "$db" revisit --all-active --literal 扫码 --json
"$bin" --db "$db" revisit --all-active --reference - --json < "$work/note.txt"
```

第二条从标准输入读取保存的笔记全文。见 [CLI 契约](../reference/cli.md#revisit)。
下面的独立样例自行新建受控合成库，使用 SDK 和真实 CLI 校验原页、补入前后、
限定范围及空范围。可用安装到临时环境的同一 Python 和 mke 替换这两个入口。

```sh
repo="$PWD"
scratch=$(mktemp -d)
(
  cd "$scratch" &&
  "$repo/.venv/bin/python" -I -B "$repo/scripts/revisit_mcp_consumer.py" \
    --mke-bin "$repo/.venv/bin/mke" --work-dir "$scratch/example"
)
```

成功回执应同时有 `status=passed`、`cli_matches=true`、`late_query_hit=false`、
`late_overlap=恢复可租`，扫描条数依次为 3、4、3、0。限定结果与补入前完全相等。
单看进程退出码无法证明有效命中。该脚本只验证合成件与协议，不表示实际检索质量。

可复跑的回归覆盖同名替换、历史版、失配引用、超限、跨范围续读、第三条以后候选和原生描述符。

```sh
uv run --locked --offline pytest -q tests/application/test_revisit.py \
  tests/interfaces/test_cli_revisit.py tests/interfaces/test_reader.py
```

## 从当前检出版本复建与回退

在包含本指南和 `mke revisit` 的干净 Git 检出目录中记录提交号，复建时使用同一提交。
包版本仍为 `0.1.7`，请检查安装后的帮助中是否有 `--note`。
本地复验环境为 Python 3.13.12、PyMuPDF 1.27.2.3、mcp 1.30.0。
先准备本机离线缓存（包括 Hatchling），再从仓库外使用锁定的运行时依赖。

```sh
git rev-parse HEAD
uv sync --locked --offline
repo="$PWD"
check=$(mktemp -d)
uv build --offline --out-dir "$check/dist"
UV_PROJECT_ENVIRONMENT="$check/env" uv sync --offline --locked --no-dev \
  --no-install-project --python "$repo/.venv/bin/python"
uv pip install --offline --no-deps --python "$check/env/bin/python" "$check"/dist/*.whl
"$check/env/bin/mke" revisit --help
(
  cd "$check" &&
  "$check/env/bin/python" -I "$repo/scripts/revisit_mcp_consumer.py" \
    --mke-bin "$check/env/bin/mke" --work-dir "$check/trial"
)
```

使用新库把前文的 `bin` 换为 `"$check/env/bin/mke"`，可对同一包复跑浏览器流程。
复核选页时，在甲乙都已入库后选择第二条，再把该件按原字节入库一次。刷新或点旧卡，
应保留所选的旧版并显示历史状态。若对读候选被挤出该组，应提示重选。
复验只覆盖本机合成件，未测真实业务资料或托管环境。

如需回退，停止阅读器，换回引文回看功能合入前的程序即可，无需迁移数据库。
旧 CLI 无法解析这些引用码。笔记中的引文和出处仍可直接阅读。
