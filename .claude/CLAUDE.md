# CLAUDE.md

Behavioral guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions as needed.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.
**Language:** 中文 (所有注释、变量名、提交信息使用中文)

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:

- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:

- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:

- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:

- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:

```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

---

**These guidelines are working if:** fewer unnecessary changes in diffs, fewer rewrites due to overcomplication, and clarifying questions come before implementation rather than after mistakes.

---

## 5. 猫猫宇航员项目专属规则

### 5.1 角色设定为所有场景设计的依据

所有飞船场景（驾驶舱、休息舱、返回舱、太空概念图等）的概念图提示词，**必须**参考 `01_猫猫角色/角色设定_猫猫宇航员.md` 中的角色设定来充实生活细节，包括但不限于：

- **饮食习惯**：薯片（海苔味/原味）、三文鱼刺身、小鱼干、猫薄荷
- **性格特征**：爱做 A/B/C 计划、情绪波动大、聪明但拖延、傲娇
- **爱好**：收集行星石头、听 lo-fi 音乐、写飞船日志、追光点游戏
- **习惯动作**：思考时歪头+尾巴画圈、满足时眯眼呼噜
- **伙伴关系**：飞船 AI "小鱼"（搭档兼损友）
- **标志性台词**："今天的薯片打开方式不对"、"我有C计划"、"小鱼，你怎么看？"

### 5.2 场景提示词编写流程

1. 先回顾 `角色设定_猫猫宇航员.md`，找到与目标场景相关的角色细节
2. 将抽象的角色设定转化为具体的可视化场景物品（便签文字、零食包装、照片标注、书籍选择等）
3. 场景中的每一件物品都应能追溯到角色的一个具体设定
4. 光线风格：明亮通透（下午阳光感），除非场景特殊需求（如夜航模式）
5. 场景整洁度：整洁但有人情味——"被用心维护的小家"而非杂乱仓库

### 5.3 生图参数偏好

- 模型：`gpt-image-2-vip`（$0.03/张，性价比优于 quality=high 的十倍差价）
- 场景图分辨率：优先 2K（2048x1152），4K 在 vip+参考图模式下容易触发 500 错误
- 超时：300s
- 终结点：场景图用 `/chat/completions`（支持参考图），纯文生图用 `/images/generations`
- 图片压缩：≥1.5MB 的参考图用 `node 04_工具脚本/compress.js` 压缩

### 5.4 文件管理

- 中间版本移入 `历史版本/` 文件夹，不删除
- 成品文件按目录归类：`01_猫猫角色/`、`02_飞船设定/`、`03_太空概念图/`、`04_工具脚本/`、`05_参考文档/`
