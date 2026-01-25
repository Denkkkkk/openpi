# openpi（中文整理版）

openpi 提供面向机器人任务的开源模型与工具，由 [Physical Intelligence 团队](https://www.physicalintelligence.company/) 发布。

当前包含三类模型：
- **π₀**：流式（flow-based）视觉-语言-动作模型（VLA）。
- **π₀-FAST**：自回归 VLA，基于 FAST action tokenizer。
- **π₀.₅**：π₀ 的升级版，具备更强的开放世界泛化能力，并引入 **knowledge insulation**；当前仅支持 flow matching head 的训练与推理。

我们提供：
- 预训练 **基座模型**（10k+ 小时机器人数据）
- 直接可用的 **微调示例与评测流程**

> 说明：π₀ 最初针对特定机器人平台训练，迁移到其他平台不一定成功，但欢迎尝试与探索。

---

## 更新
- 2025/09：加入 PyTorch 支持
- 2025/09：发布 π₀.₅
- 2025/09：DROID 训练加入改进的 idle filter
- 2025/06：新增 DROID 全量训练指引

---

## 环境要求
| 模式 | 显存要求 | 示例 GPU |
| --- | --- | --- |
| 推理 | > 8GB | RTX 4090 |
| LoRA 微调 | > 22.5GB | RTX 4090 |
| 全量微调 | > 70GB | A100 (80GB) / H100 |

仅测试过 Ubuntu 22.04。

---

## 安装
克隆仓库并拉取子模块：

```bash
git clone --recurse-submodules git@github.com:Physical-Intelligence/openpi.git
# 或：
git submodule update --init --recursive
```

使用 [uv](https://docs.astral.sh/uv/) 安装依赖：

```bash
GIT_LFS_SKIP_SMUDGE=1 uv sync
GIT_LFS_SKIP_SMUDGE=1 uv pip install -e .
```

> `GIT_LFS_SKIP_SMUDGE=1` 是为了拉取 LeRobot 依赖。

如遇环境问题可使用 Docker，见 `docs/docker.md`。

---

## 模型检查点（Checkpoints）

### 基座模型
| 模型 | 用途 | Checkpoint |
| --- | --- | --- |
| π₀ | 微调 | `gs://openpi-assets/checkpoints/pi0_base` |
| π₀-FAST | 微调 | `gs://openpi-assets/checkpoints/pi0_fast_base` |
| π₀.₅ | 微调 | `gs://openpi-assets/checkpoints/pi05_base` |

### 已微调模型
| 模型 | 用途 | Checkpoint |
| --- | --- | --- |
| π₀-FAST-DROID | 推理 | `gs://openpi-assets/checkpoints/pi0_fast_droid` |
| π₀-DROID | 微调 | `gs://openpi-assets/checkpoints/pi0_droid` |
| π₀-ALOHA-* | 推理 | `gs://openpi-assets/checkpoints/pi0_aloha_*` |
| π₀.₅-LIBERO | 推理 | `gs://openpi-assets/checkpoints/pi05_libero` |
| π₀.₅-DROID | 推理/微调 | `gs://openpi-assets/checkpoints/pi05_droid` |

默认会自动下载并缓存到 `~/.cache/openpi`，可通过 `OPENPI_DATA_HOME` 指定路径。

---

## 推理（Inference）

```python
from openpi.training import config as _config
from openpi.policies import policy_config
from openpi.shared import download

config = _config.get_config("pi05_droid")
checkpoint_dir = download.maybe_download("gs://openpi-assets/checkpoints/pi05_droid")

policy = policy_config.create_trained_policy(config, checkpoint_dir)

action_chunk = policy.infer(example)["actions"]
```

更多示例见 `examples/inference.ipynb`。

---

## 微调（Fine-tuning）

1) 计算归一化统计：

```bash
uv run scripts/compute_norm_stats.py --config-name pi05_libero
```

2) 启动训练：

```bash
XLA_PYTHON_CLIENT_MEM_FRACTION=0.9 uv run scripts/train.py pi05_libero --exp-name=my_experiment --overwrite
```

训练说明详见 `README.md` 与 `docs/norm_stats.md`。

---

## LIBERO 评测
详细流程见 `examples/libero/README.md`。

**推荐使用 Docker**：
```bash
# 允许 X11
sudo xhost +local:docker

# 运行默认 checkpoint 与任务集（默认是 pi05_libero）
SERVER_ARGS="--env LIBERO" docker compose -f examples/libero/compose.yml up --build

# 如遇 EGL 问题可改用 glx
MUJOCO_GL=glx SERVER_ARGS="--env LIBERO" docker compose -f examples/libero/compose.yml up --build
```

自定义 checkpoint 与任务集：
```bash
# 使用自定义 checkpoint
export SERVER_ARGS="--env LIBERO policy:checkpoint --policy.config pi05_libero --policy.dir ./my_custom_checkpoint"

# 切换到 libero_10 任务集
export CLIENT_ARGS="--args.task-suite-name libero_10"
```

---

## PyTorch 支持

PyTorch 版本支持 π₀ 与 π₀.₅ 的推理与微调（不支持 FAST、LoRA、EMA、FSDP）。

关键步骤：
```bash
uv sync
uv pip show transformers
cp -r ./src/openpi/models_pytorch/transformers_replace/* .venv/lib/python3.11/site-packages/transformers/
```

JAX → PyTorch 转换：
```bash
uv run examples/convert_jax_model_to_pytorch.py \
  --checkpoint_dir /path/to/jax/checkpoint \
  --config_name <config name> \
  --output_path /path/to/converted/pytorch/checkpoint
```

---

如需更完整的说明，请参考原始英文版 `README.md`。
