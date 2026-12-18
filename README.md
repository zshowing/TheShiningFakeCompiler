# The Shining Fake Compiler
It's a fake compiler that repeatedly printing "All work and no play makes Jack a dull boy."(with a variety of typos) after it starts "compiling" in a few seconds.

## 快速开始

无需安装任何第三方依赖，只需要 **Python 3.10+**。

```bash
git clone [https://github.com/zshowing/TheShiningFakeCompiler.git](https://github.com/zshowing/TheShiningFakeCompiler.git)
cd TheShiningFakeCompiler
python3 build.py
```

### 常用玩法

```bash
# 完整四幕式演出（默认）：正常编译 → 微妙异常 → 链接崩溃 → 打字机失控
python3 build.py

# 忠实复刻初版风格：日志回放后直接进入纯文本错字循环
python3 build.py --mode classic

# 跳过编译日志，直接进入打字机手稿模式
python3 build.py --mode typewriter

# 自定义台词 + 1.6 倍速 + 输出 18 行后自动结束（适合录屏或演示）
python3 build.py --phrase "All work and no play makes Jack a dull boy." --seed 237 --speed 1.6 --lines 18
```

---

## 命令行参数

| 参数 | 默认值 | 说明 |
| :--- | :--- | :--- |
| `--mode` | `cinematic` | 演出模式：`cinematic`（四幕式完整演出）、`classic`（初版纯文本循环）、`typewriter`（直奔打字机阶段） |
| `--phrase` | `"All work and no play makes Jack a dull boy."` | 崩坏阶段循环敲击的台词，支持任意标点与自定义文本 |
| `--log` | `./log-trim.log` | 指定用于前期伪装的编译日志文件；若文件缺失，自动降级为内置合成构建日志 |
| `--speed` | `1.0` | 全局播放倍率（`> 1` 加速，`< 1` 放慢） |
| `--lines` | 无限制 | 限制打字机阶段的输出行数，适合定时停止、测试或录制演示 GIF |
| `--seed` | 随机 | 固定随机种子（例如 `237`），用于生成完全可复现的输出序列 |
| `--no-color` | 关闭 | 禁用 ANSI 终端配色（同时自动尊重 `NO_COLOR` 环境变量与非 TTY 重定向） |
| `--no-trap` | 关闭 | 关闭 `Ctrl+C` 首次拦截彩蛋，按一次即立刻退出 |
| `--bell` | 关闭 | 在致命报错和部分回车时触发终端提示音（`\a`） |

---

## 致敬《闪灵》（The Shining, 1980）

本项目致敬斯坦利·库布里克（Stanley Kubrick）执导的经典心理恐怖电影《闪灵》中最令人毛骨悚然的一幕：温迪在全景酒店（Overlook Hotel）的大厅里翻开丈夫杰克·托伦斯写了一整个冬天的“小说手稿”，发现厚厚一叠稿纸上反复敲满的只有同一句谚语——*“All work and no play makes Jack a dull boy.”*

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](#快速开始)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen.svg)](#快速开始)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)

![TheShiningFakeCompiler Demo](assets/demo.gif)
