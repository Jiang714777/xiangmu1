# Python 功能回归修复助手

给 Python 开源库维护者复查功能回归用的本地原型。输入历史 issue，模型搜索与读取指定源码，提出一处修改。操作者审核 diff 后，程序在单次运行的副本上应用修改并运行开发测试。会话结束时再跑独立测试，检查边界行为和原有用法。

项目对应复旦 llm-beginner 任务五的工具调用循环、任务六的代码定位与测试迭代。每轮由 Python 校验模型 JSON 并执行一个工具。对照实验只改变开发测试结果是否回传给模型。 [任务五](https://github.com/nndl/llm-beginner/tree/master/task-5-tool-agent) · [任务六](https://github.com/nndl/llm-beginner/tree/master/task-6-coding-agent)

## 第一步试跑

在 PowerShell 进入本目录后执行。已用 Python 3.12 验证，演练只用标准库。

```powershell
python agent.py --scripted
```

预期输出如下。脚本模拟了模型动作，用来检查整条流程。其结果不用于报告模型能力。

```text
baseline: dev=FAIL verify=FAIL
final: dev=PASS verify=PASS
Mode: scripted-smoke-test | Feedback: full | Status: finished
```

终端会给出 report.json 的路径。依次查看 trace 里的搜索、读取、补丁、开发测试回传，再看 final.verify 的独立测试。每次运行创建独立副本，原始练习文件和依赖目录保持原样。未通过最终测试时，命令返回退出码 1。

## 真实案例

Click 的用户从 8.2.1 升到 8.3.0 后报告，共用同一个参数的两个开关选项会在一种声明顺序下丢失默认值。这个问题修于 8.3.1。项目用 8.3.0 作为出错版本。开发测试重现默认值丢失，独立测试覆盖声明顺序、显式参数优先级和无默认值行为。 [原始 issue](https://github.com/pallets/click/issues/3071) · [上游发布说明](https://click.palletsprojects.com/en/stable/changes/#version-8-3-1)

```powershell
python -m pip install --no-deps --target .\dependencies\click830 click==8.3.0
python agent.py --case click-3071 --click-source .\dependencies\click830 --baseline-only
```

基线预期显示 dev=FAIL verify=FAIL，退出码 1。展开报告中的 baseline.dev.output，核对失败是默认值断言得到了 None。出现导入异常时，应先修复实验环境。

## 接本地模型

项目支持本地 OpenAI 兼容的 /v1/chat/completions 接口。例如已运行 Ollama 服务时，可以启动以下实验。也可用 llama.cpp，将 --base-url 改为对应的本地地址，将 --model 改为服务公布的模型名。 [Ollama 接口](https://docs.ollama.com/api/openai-chat-completions) · [llama.cpp 服务文档](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md)

```powershell
ollama pull qwen2.5-coder:3b
python agent.py --case title-search --model qwen2.5-coder:3b
```

模型提出修改时会看到 diff。只在理解改动后输入 y。运行目录副本用于保护原文件，Python 测试进程依然能访问系统资源。只在受信任的案例上执行经过审核的补丁。

本工作区已经下载并校验了 llama.cpp Windows CPU 版和 Qwen 1.5B 四位权重。从工作区根目录运行以下命令，启动本地推理、试跑练习案例，并在退出后停止服务。压缩包只包含项目源码，换电脑时需要自己提供同类运行程序和 GGUF 权重。

```powershell
.\outputs\project-one\run-local.ps1 -Server .\work\project-one-model\runtime\llama-server.exe -Weights .\work\project-one-model\qwen2.5-coder-1.5b-instruct-q4_k_m.gguf
```

## 做一次有无反馈的对照

```powershell
python agent.py --case click-3071 --click-source .\dependencies\click830 --model qwen2.5-coder:3b --feedback full --max-steps 10
python agent.py --case click-3071 --click-source .\dependencies\click830 --model qwen2.5-coder:3b --feedback none --max-steps 10
```

两组使用同样的 issue、初始代码、模型、温度和最多行动数。每次通过审核的修改后，两组都跑开发测试，只有 full 组收到测试输出。最终判定用开发测试与独立测试都通过。独立测试从未回传给模型。记录两组的通过状态、行动数、补丁数和被拒绝的操作。人工只做同标准的补丁审核，提前定好拒绝条件，避免一组获得额外修复提示。

当前包含一个真实历史案例和一个练习案例。真实问题和修复方案已公开，模型有可能见过。阶段结论来自选定案例的离线回放，等扩充并锁定更多案例后再汇报成功率。计时包含人工审核时间，记录在 wall_seconds_including_review。

## 从哪三处读起

1. checks.py 定义开发测试和独立测试，先理解什么叫复现失败。
2. agent.py 的 apply_action 把模型的 JSON 转成搜索、阅读或修改。
3. agent.py 的 execute 管理最多几轮、何时回传结果、何时退出并生成报告。

## 已验证

| 验证项 | 结果 |
|---|---|
| 练习案例，预设动作演练 | 补丁前开发测试与独立测试失败，补丁后两组通过。 |
| Click 8.3.0，真实历史版本 | 不传参数时出现 None，复现默认值丢失。显式传参的测试仍通过。 |
| Click 8.3.1，上游修复版本 | 同一套开发测试和独立测试全部通过，共 4 条。 |
| 反馈切换 | 两组从相同源码开始。两组都执行开发测试，无反馈组的模型消息中没有测试输出。 |
| 拒绝补丁 | 不修改源码副本，不运行该补丁的开发测试。 |
| 真实 Qwen 1.5B，标题搜索练习 | 有反馈与无反馈组各调用 4 次，均生成同一个补丁。开发测试通过，独立测试未通过。 |
| 真实 Qwen 1.5B，Click 历史问题 | 有反馈组用完 10 步，未产出可接受的补丁。此轮没有回传修改后的测试结果。 |

上游修复版本的结果只用来校验测试。练习案例的两组都遗漏了去首尾空格和 Unicode 大小写处理。下一次练习，可以新增一个与独立测试用不同输入的空格开发用例，再比较收到失败反馈后模型是否会继续修订。

[查看实际运行轨迹](first-run.json)。这几次试跑只用于检验系统，当前还无法判断测试反馈在真实缺陷上的总体收益。
