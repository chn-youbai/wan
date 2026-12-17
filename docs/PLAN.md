# 汕头市潮阳实验学校（老校区）3D 精细建模与网页漫游实施方案

## 目标概述

在挂载仓库 [wan](file:///home/antigravity/chn-youbai/wan) 中，采用 **“无头 Blender 4.0 Python 程序化高精度建模（导出标准 `.glb`）+ Vite / TypeScript / Three.js PBR 实时渲染网页”** 的双阶段管线，还原**汕头市潮阳实验学校老校区（本部：高中部 + 小学部，城北四路与环市东路交汇处）**的经典校园风貌。

按照你的要求，全部开发工作拆分为 **5 个渐进式子任务（Milestone 1 ~ 5）**。**每完成一个子任务，我都将完成自动化校验、执行 `git commit` 并推送至 `chn-youbai/wan` 远端仓库，然后立即暂停汇报，等待你发出“下一个”指令后再继续推进。**

---

## User Review Required

> [!IMPORTANT]
> **分阶段暂停与提交机制**：请确认下方的 **5 个子任务拆分粒度** 是否合适。点击 **Proceed**（或回复“开始”）后，我将**仅执行「子任务 1」**，完成后提交代码并暂停等待你的指令。

---

## 分阶段子任务执行路线图（5 个里程碑）

```mermaid
flowchart LR
    T1["子任务 1: 工程底座 + PBR 纹理与文化标牌烘焙"] -->|"commit & push + 暂停"| T2["子任务 2: 建筑构件库 + 主校门/广场/教学楼群 GLB"]
    T2 -->|"commit & push + 暂停"| T3["子任务 3: 运动场/泳池/食堂面包房/宿舍 + 高三教室内景 GLB"]
    T3 -->|"commit & push + 暂停"| T4["子任务 4: Three.js PBR 渲染器 + 四时段光影系统"]
    T4 -->|"commit & push + 暂停"| T5["子任务 5: 多视角漫游 + 文化导览卡片 + 完整验收"]
```

### 子任务 1：工程底座初始化与潮实专属 PBR 贴图烘焙系统
- **执行内容**：
  1. 安装云端构建依赖（`blender` 4.0.2、`python3-pil`、`fonts-noto-cjk` 中文字体）；
  2. 在 `/home/antigravity/chn-youbai/wan` 初始化 Vite + TypeScript + Three.js 工程结构、`.gitignore` 与构建脚本；
  3. 编写并运行 `blender_pipeline/generate_textures.py`，程序化生成全套高清 PBR 贴图（潮实红白外墙砖贴图与砖缝法线贴图、400m 标准 8 跑道刻度与草坪贴图、“汕头市潮阳实验学校”烫金校名、“育人为本，质量立校”与“养德、迪智、励志、创优”标牌、高考荣耀喜报展板、高一/二/三食堂与“实校面包房”招牌、高三教室励志横幅、晚自习窗户发光遮罩）。
- **完成校验与暂停节点**：验证所有贴图分辨率与中文排版正常、`npm run typecheck` 通过 $\rightarrow$ `git commit` & `git push` 至 `chn-youbai/wan` $\rightarrow$ **暂停，等待你指令进入子任务 2**。

### 子任务 2：Blender 高精度建筑构件库与核心教学礼仪区 `.glb` 建模
- **执行内容**：
  1. 编写 `blender_pipeline/arch_primitives.py`（带 `Bevel` 倒角的凹陷铝合金窗框、空调百叶机位、华南遮阳外廊立柱与护栏、大王椰与修剪榕树构件）；
  2. 编写 `blender_pipeline/build_campus.py`（第一阶段）与 `verify_glb.py`，完成**城北四路主校门广场、升旗台、校训石刻、高考荣耀喜报长廊、行政图书综合楼（含楼顶立体字）、高中部连廊教学楼群与实验楼、西翼小学部院落**建模，导出首版 `public/models/chaoshi_campus.glb`。
- **完成校验与暂停节点**：运行 `verify_glb.py` 校验命名建筑节点、PBR 材质内嵌完整性与三角面数 $\rightarrow$ `git commit` & `git push` $\rightarrow$ **暂停，等待你指令进入子任务 3**。

### 子任务 3：体育中心、寄宿生活区（含实校面包房）与“潮实高三标准教室”内景 `.glb`
- **执行内容**：
  1. 扩展 `blender_pipeline/build_campus.py`（第二阶段）：补齐东翼 **400 米标准塑胶运动场 + 白色张拉膜主席看台、室外 50m 标准泳池、灯光篮球场矩阵**，以及北侧 **高中生阳台公寓群、高一/二/三食堂与“实校面包房”门头、全校路灯与园林微景观**，更新完整版 `public/models/chaoshi_campus.glb`；
  2. 编写 `blender_pipeline/build_classroom.py`，生成高精度 **`public/models/chaoshi_classroom.glb`**（多媒体电子白板讲台、48 套带高耸复习书堆与试卷的课桌椅、中央空调出风口、国旗与“拼搏百天，圆梦清北”横幅），空间坐标精确嵌入高中主教学楼三楼开间。
- **完成校验与暂停节点**：运行 `verify_glb.py` 校验外景与教室两个 `.glb` 资产的面数（目标合计 `170,000+` 三角面）与贴图内嵌状态 $\rightarrow$ `git commit` & `git push` $\rightarrow$ **暂停，等待你指令进入子任务 4**。

### 子任务 4：Three.js PBR 渲染引擎与四时段动态光影系统
- **执行内容**：
  1. 编写 `src/scene/CampusExperience.ts`：实现双 `.glb` 异步加载进度画面、`ACESFilmic` 色调映射、柔和阳光阴影、泳池动态水波纹着色器，以及 `UnrealBloomPass` 夜晚辉光后期处理；
  2. 编写 `src/scene/LightingSystem.ts` 与顶部时段切换 UI：支持**清晨晨读 / 晴朗白昼 / 傍晚夕阳 / 晚自习亮灯（整栋教学楼灯火通明 + 面包房与路灯亮起）**四种氛围实时平滑过渡；
  3. 启动本地开发服务器并通过内置浏览器验证四时段真实渲染画面。
- **完成校验与暂停节点**：浏览器零报错渲染验证 + `npm run build` 通过 $\rightarrow$ `git commit` & `git push` $\rightarrow$ **暂停，等待你指令进入子任务 5**。

### 子任务 5：多视角漫游控制、潮实文化导览卡片与最终验收交付
- **执行内容**：
  1. 编写 `src/controls/CameraRig.ts`：支持**沙盘鸟瞰旋转（Orbit）**、**地面 1.7m 第一人称键盘漫步（`WASD` + 防穿墙碰撞）**，以及底部胶囊导航栏 **8 大地标与“穿窗飞入高三标准教室”一键平滑镜头飞跃**；
  2. 编写 `src/interaction/BuildingGuide.ts` 与 `src/data/campusLandmarks.ts`：实现鼠标悬停建筑高亮、点击弹出潮实文化与荣誉介绍卡片（涵盖建校背景、清北基地荣誉、分区食堂与实校面包房记忆等）；
  3. 全功能浏览器交互巡检与多角度截图，生成 `walkthrough.md` 完整交付报告。
- **完成校验与收官节点**：全量类型检查、生产构建与浏览器交互测试通过 $\rightarrow$ 最终 `git commit` & `git push` 至 `chn-youbai/wan` $\rightarrow$ **全部交付完成**。

---

## 老校区（本部）1:1 米制空间布局规划（约 `380m × 320m`）

以主校门南侧**城北四路**为基准轴线（坐标原点 `(0, 0, 0)` 位于礼仪广场中心）：

```mermaid
flowchart TD
    subgraph NorthZone["北侧：寄宿生活与运动拓展区"]
        Dorm["高中部学生公寓群 (带独立阳台/空调百叶)"]
        Canteen["综合餐饮中心 (高一/高二/高三食堂 + 老校区实校面包房)"]
        Pool["室外 50m 标准游泳池 + 灯光篮球场矩阵"]
    end

    subgraph CenterZone["中轴与东西两翼：核心教学与体育区"]
        Primary["西翼：小学部独立院落 + 风雨操场"]
        AdminLib["中轴核心：行政图书综合楼 (楼顶立体字：育人为本 质量立校)"]
        HighSchool["中东翼：高中部连廊教学楼群 + 实验楼 (含 3F 可飞入标准教室)"]
        Stadium["东翼：400m 标准 8 跑道塑胶运动场 + 白色张拉膜主席看台"]
    end

    subgraph SouthZone["南侧：主入口与荣耀礼仪轴"]
        Plaza["升旗礼仪广场 + 校训文化石 (养德 迪智 励志 创优) + 高考荣耀喜报长廊"]
        Gate["城北四路主校门 (烫金校名大字 / 门卫室 / 大王椰迎宾大道)"]
    end

    Road["城北四路 (城市道路与绿化带)"] --- Gate
    Gate --- Plaza
    Plaza --- AdminLib
    AdminLib --- HighSchool
    Plaza --- Primary
    HighSchool --- Stadium
    HighSchool --- Canteen
    Canteen --- Dorm
    Stadium --- Pool
```

---

## 核心目录与文件结构清单

### 组件一：Blender 4.0 程序化精细建模管线 (`blender_pipeline/`)
- #### [NEW] `blender_pipeline/generate_textures.py`（子任务 1）
- #### [NEW] `blender_pipeline/arch_primitives.py`（子任务 2）
- #### [NEW] `blender_pipeline/build_campus.py`（子任务 2 & 3）
- #### [NEW] `blender_pipeline/build_classroom.py`（子任务 3）
- #### [NEW] `blender_pipeline/build_all.py` & `blender_pipeline/verify_glb.py`（子任务 2 & 3）

### 组件二：Three.js PBR 交互漫游网页应用 (`src/`)
- #### [NEW] `package.json`, `tsconfig.json`, `vite.config.ts`, `index.html`（子任务 1）
- #### [NEW] `src/styles/index.css`（子任务 1 基础令牌，子任务 4 & 5 完善交互面板）
- #### [NEW] `src/scene/CampusExperience.ts` & `src/scene/LightingSystem.ts`（子任务 4）
- #### [NEW] `src/controls/CameraRig.ts`（子任务 5）
- #### [NEW] `src/interaction/BuildingGuide.ts` & `src/data/campusLandmarks.ts`（子任务 5）

---

## Verification Plan

### Automated Tests & Asset Validation
1. **每个建模子任务（子任务 2、3）**：执行 `blender --background --python blender_pipeline/build_all.py` 与 `python3 blender_pipeline/verify_glb.py`，自动化断言 `.glb` 节点树、三角面数与内嵌 PBR 贴图数量；
2. **每个前端子任务（子任务 1、4、5）**：执行 `npm run typecheck` 与 `npm run build`，确保零 TypeScript 编译或打包错误；
3. **每个子任务末尾**：执行 `git status` 确认无临时垃圾文件混入，提交清晰的阶段性 commit 并 `git push` 到 `chn-youbai/wan`。

### Browser Visual Verification
- 在子任务 4 与子任务 5 中启动本地开发服务器，通过内置 `browser` 子智能体实际打开网页检验 3D 渲染帧画面、四时段光影切换、飞入高三标准教室内景、第一人称漫步以及点击建筑弹出导览卡片的完整交互体验。


---

## 当前已完成里程碑与 Three.js 坐标映射参考（供子任务 4 & 5 衔接）

- **已完成状态**：
  - [x] **子任务 1**：Vite + TypeScript + Three.js 工程底座与 29 张潮实专属 PBR/中文标牌烘焙管线（`blender_pipeline/generate_textures.py`）
  - [x] **子任务 2**：Blender 4.0 建筑构件库（`arch_primitives.py`）与主校门/礼仪广场/行政图书楼/高中部连廊楼群/小学部院落
  - [x] **子任务 3**：400m 张拉膜看台运动场、50m 标准泳池与灯光篮球场、高一/二/三食堂与“实校面包房”门头、寄宿学生公寓群（导出 `public/models/chaoshi_campus.glb`，39.09 MB，436,596 三角面），以及嵌入高中笃行楼三楼东南开间的 48 座高三标准多媒体教室（导出 `public/models/chaoshi_classroom.glb`，5.72 MB，69,036 三角面）
  - [ ] **子任务 4**：Three.js PBR 渲染引擎与四时段（清晨/白昼/夕阳/晚自习）动态光影系统
  - [ ] **子任务 5**：多视角漫游控制（Orbit / `WASD` 漫步 / 8 地标+高三教室镜头飞跃）、潮实文化导览卡片与总体验收

- **重跑建模环境依赖（如需在新机器重建 `.glb`）**：
  - `sudo apt-get update && sudo apt-get install -y blender python3-pil python3-numpy fonts-noto-cjk`
  - `npm run build:models`

- **Blender (`+Z up`) 到 glTF / Three.js (`+Y up`) 精确坐标换算**（`export_yup=True`：`X_three = X_blender`, `Y_three = Z_blender`, `Z_three = -Y_blender`）：
  - `BLDG_MainGate`（城北四路主校门）：Three.js 中心约 `(0, 4.5, 90)`（面向 `+Z` 正南城北四路）
  - `BLDG_HonorGallery`（升旗台 / 校训石 / 荣耀长廊）：Three.js `X in [-30, 30]`, `Z in [24, 78]`
  - `BLDG_AdminLibrary`（行政图书综合楼 + 楼顶标语）：Three.js 中心 `(0, 14, -8)`
  - `BLDG_HighSchool`（高中部连廊教学楼群）：Three.js `X in [16, 82]`, `Z in [-113, -37]`
  - `ROOM_ChaoshiClassroom`（笃行楼 3F 高三标准教室内景）：Three.js 室内范围 `X in [61.82, 73.98]`, `Y in [8.53, 12.09]`, `Z in [-49.06, -38.94]`（东墙多媒体电子白板讲台在 `X = 73.85`，面朝 `-X`）
  - `BLDG_PrimarySchool`（西翼小学部与风雨操场）：Three.js 中心 `(-96, 8, 5)` 至 `Z = -43`
  - `BLDG_Stadium`（东翼 400m 运动场与张拉膜主席台）：Three.js 中心 `(156, 0.2, -14)`（主席台位于西侧 `X = 99, Z = -14`）
  - `BLDG_SwimmingPool`（室外 50m 泳池与灯光篮球场）：Three.js 泳池中心 `(-74, 0.46, -89.5)`，篮球场中心 `(-120, 0.13, -87)`
  - `BLDG_CanteenBakery`（高一/二/三食堂与实校面包房）：Three.js 食堂中心 `(2, 7, -144)`，实校面包房门头位于 `(46.8, 2.8, -136.8)`（朝向 `+Z` 南侧林荫道）
  - `BLDG_Dormitory`（东/西区 7 层寄宿学生公寓群）：Three.js 东区 `(138, 12, -156)`，西区 `(-98, 12, -156)`
