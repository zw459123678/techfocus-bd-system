# Docx JSON 模块化方案

目标：
- 准备一个带格式的基础 docx 模板（业务内容先留空）
- 用一个按模块拆分的 JSON 文件承载内容
- 用 Python 脚本根据 JSON + 模板复原出完整文档

## 设计原则
1. **格式和内容分离**
   - docx 负责样式、排版、页眉页脚、表格风格
   - JSON 负责业务内容
2. **模块稳定**
   - 同一类文档尽量用同一套 section keys
3. **允许占位**
   - 模块可空，模板仍能生成完整文档骨架
4. **可逆**
   - 后续可考虑从已知文档抽取成 JSON，再复原

## JSON 顶层结构建议
```json
{
  "document_type": "capability_response",
  "template_version": "v1",
  "meta": {
    "title": "...",
    "subtitle": "...",
    "prepared_by": "TechFocus LLC",
    "opportunity_name": "...",
    "notice_id": "...",
    "agency": "...",
    "notice_type": "...",
    "deadline": "...",
    "inactive_date": "...",
    "set_aside": "...",
    "naics_code": "...",
    "url": "..."
  },
  "sections": [
    {
      "key": "executive_summary",
      "title": "1. Executive Summary",
      "type": "rich_text",
      "blocks": [
        {"type": "paragraph", "text": "..."},
        {"type": "bullet", "text": "..."}
      ]
    }
  ],
  "contacts": {
    "primary_poc": {...},
    "technical_poc": {...},
    "submitted_to": {...}
  },
  "appendices": []
}
```

## 推荐模块拆分
### A. 元信息 meta
用于封面 / 概览表
- title
- subtitle
- opportunity_name
- notice_id
- agency
- office
- notice_type
- posted_date
- deadline
- inactive_date
- set_aside
- naics_code
- url
- package_type

### B. sections
每个 section 一个对象：
- key: 稳定机器键
- title: 显示标题
- type: rich_text / table / checklist / contacts
- blocks: 内容块列表

推荐 key：
- executive_summary
- customer_need
- solution_overview
- technical_approach
- implementation_plan
- corporate_capabilities
- past_performance
- staffing_and_key_personnel
- tools_and_operational_support
- points_of_contact_and_closing

### C. contacts
联系人拆成结构化字段，便于模板拼接

### D. appendices
可选附录

## blocks 结构建议
统一使用 blocks，减少模板复杂度：
```json
{"type": "paragraph", "text": "..."}
{"type": "bullet", "text": "..."}
{"type": "numbered", "text": "..."}
{"type": "subheading", "text": "..."}
{"type": "table", "rows": [["A","B"],["C","D"]]}
```

## Python 复原脚本职责
1. 读取 JSON
2. 生成基础 docx（或加载模板）
3. 渲染封面与 metadata
4. 逐 section 写入 blocks
5. 输出 docx

## 与现有代码衔接建议
- 保留 `app/proposal_docx.py` 作为现有生成器
- 新增独立脚本，例如：
  - `scripts/docx/build_modular_template.py`
  - `scripts/docx/render_docx_from_json.py`
- 先不要大改现有 pipeline，先把“模板 + JSON → DOCX”单独跑通

## 交付建议
第一阶段：
1. 定义 JSON schema/example
2. 生成一个基础模板 docx
3. 编写 render 脚本
4. 用 `TechFocus_KMSS_v2.docx` 的结构做一个示例 JSON

第二阶段：
1. 从真实文档半自动提取 JSON
2. 接到业务 pipeline
