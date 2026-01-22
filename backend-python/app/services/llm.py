from zhipuai import ZhipuAI
from openai import AsyncOpenAI
import httpx
import json
import logging
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class LLMService:
    """LLM 翻译和提炼服务"""
    
    def __init__(self, config):
        self.config = config
        self.provider = config.provider
        
        # 初始化智谱 AI 客户端
        if self.provider == 'zhipu' and config.zhipu.api_key:
            self.zhipu_client = ZhipuAI(api_key=config.zhipu.api_key)
        else:
            self.zhipu_client = None
        
        # 初始化 Kimi 客户端
        if self.provider == 'kimi' and config.kimi.api_key:
            self.kimi_client = AsyncOpenAI(
                api_key=config.kimi.api_key,
                base_url="https://api.moonshot.cn/v1"
            )
        else:
            self.kimi_client = None
    
    async def translate_and_summarize(
        self, 
        transcript: str, 
        video_title: str = ""
    ) -> Dict:
        """翻译并提炼视频内容"""
        if self.provider == 'zhipu':
            return await self.process_with_zhipu(transcript, video_title)
        elif self.provider == 'minimax':
            return await self.process_with_minimax(transcript, video_title)
        elif self.provider == 'kimi':
            return await self.process_with_kimi(transcript, video_title)
        else:
            return {
                'success': False,
                'error': f'不支持的 LLM 服务商: {self.provider}'
            }
    
    async def process_with_zhipu(
        self, 
        transcript: str, 
        video_title: str
    ) -> Dict:
        """使用智谱 AI 处理"""
        if not self.zhipu_client:
            return {
                'success': False,
                'error': '智谱 AI 未配置，请在 config.yaml 中填入 API Key'
            }
        
        prompt = self._build_prompt(transcript, video_title)
        
        try:
            response = self.zhipu_client.chat.completions.create(
                model=self.config.zhipu.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=4000
            )
            
            content = response.choices[0].message.content
            return self._parse_response(content)
            
        except Exception as e:
            logger.error(f"智谱 AI 调用失败: {e}", exc_info=True)
            return {
                'success': False,
                'error': f'智谱 AI 处理失败: {str(e)}'
            }
    
    async def process_with_minimax(
        self, 
        transcript: str, 
        video_title: str
    ) -> Dict:
        """使用 MiniMax 处理"""
        config = self.config.minimax
        if not config.api_key or not config.group_id:
            return {
                'success': False,
                'error': 'MiniMax 未配置'
            }
        
        prompt = self._build_prompt(transcript, video_title)
        
        try:
            logger.info(f"调用 MiniMax API, model={config.model}, group_id={config.group_id}")
            
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    'https://api.minimax.chat/v1/text/chatcompletion_v2',
                    json={
                        'model': config.model,
                        'messages': [{'role': 'user', 'content': prompt}],
                        'temperature': 0.7,
                        'max_tokens': 4000
                    },
                    headers={
                        'Authorization': f'Bearer {config.api_key}',
                        'Content-Type': 'application/json'
                    },
                    params={'GroupId': config.group_id}
                )
                
                logger.info(f"MiniMax API 响应状态码: {response.status_code}")
                
                # 检查响应状态
                if response.status_code != 200:
                    error_text = response.text
                    logger.error(f"MiniMax API 错误响应: {error_text}")
                    return {
                        'success': False,
                        'error': f'MiniMax API 返回错误 {response.status_code}: {error_text}'
                    }
                
                data = response.json()
                logger.info(f"MiniMax API 响应数据: {json.dumps(data, ensure_ascii=False)[:200]}")
                
                # 检查响应格式
                if 'choices' not in data or len(data['choices']) == 0:
                    logger.error(f"MiniMax 响应格式错误: {data}")
                    return {
                        'success': False,
                        'error': f'MiniMax 响应格式错误: {data}'
                    }
                
                content = data['choices'][0]['message']['content']
                logger.info(f"获取到 LLM 响应，长度: {len(content)} 字符")
                
                return self._parse_response(content)
                
        except httpx.TimeoutException as e:
            logger.error(f"MiniMax 调用超时: {e}")
            return {
                'success': False,
                'error': f'MiniMax 调用超时: {str(e)}'
            }
        except Exception as e:
            logger.error(f"MiniMax 调用失败: {e}", exc_info=True)
            return {
                'success': False,
                'error': f'MiniMax 处理失败: {str(e)}'
            }
    
    async def process_with_kimi(
        self, 
        transcript: str, 
        video_title: str
    ) -> Dict:
        """使用 Kimi (Moonshot AI) 处理"""
        if not self.kimi_client:
            return {
                'success': False,
                'error': 'Kimi 未配置,请在 config.yaml 中填入 API Key'
            }
        
        prompt = self._build_prompt(transcript, video_title)
        
        try:
            logger.info(f"调用 Kimi API, model={self.config.kimi.model}")
            
            response = await self.kimi_client.chat.completions.create(
                model=self.config.kimi.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=4000
            )
            
            content = response.choices[0].message.content
            logger.info(f"获取到 Kimi 响应,长度: {len(content)} 字符")
            
            return self._parse_response(content)
            
        except Exception as e:
            logger.error(f"Kimi 调用失败: {e}", exc_info=True)
            return {
                'success': False,
                'error': f'Kimi 处理失败: {str(e)}'
            }
    
    def _build_prompt(self, transcript: str, video_title: str) -> str:
        """构建通用的 NotebookLM 风格 Prompt"""
        return f"""你是一位资深的内容分析专家，擅长深度解读和结构化提炼。请对以下 YouTube 视频进行全面分析，生成类似 NotebookLM 风格的高质量中文总结。

视频标题: {video_title or '未知'}

字幕内容:
{transcript}

请按照以下 JSON 格式输出（只输出 JSON，不要其他内容）:
{{
  "title": "视频标题的精准中文翻译",
  "introduction": "开篇引言（100-150字）：简要介绍视频背景、主讲人/主题、核心议题，为读者建立整体认知框架",
  "thematicAnalysis": [
    {{
      "theme": "主题1标题（根据视频内容提炼，如：核心技术原理、商业模式分析、个人观点等）",
      "content": "深度分析内容（300-500字）：\\n\\n• **核心观点**：提炼主要论点和立场\\n• **关键数据**：保留所有具体的时间、数字、百分比、预测等\\n• **生动表述**：引用原文中的比喻、金句、特色表达\\n• **深层解读**：分析观点背后的逻辑、意义、影响和价值\\n• **实际案例**：具体的例子、场景、应用或故事"
    }}
  ],
  "insights": [
    "洞察1：提炼视频中的深刻见解、独特观点或创新思考（80-150字）",
    "洞察2：如果是访谈/演讲，包含主讲人的个人立场、价值判断、未来预测",
    "洞察3：如果是教程/分析，总结方法论、设计思路或最佳实践"
  ],
  "metaphorSummary": "用一个生动的比喻或类比来总结全文（150-250字）：将复杂概念用通俗易懂的方式呈现，帮助读者建立直观理解。可以是类比、故事、场景化描述等",
  "keywords": ["关键词1", "关键词2", "关键词3", "关键词4", "关键词5"],
  "actionableSteps": [],
  "resources": []
}}

## 📋 核心要求（通用于所有视频类型）：

### 1. 主题化分析（thematicAnalysis）- 必需
**目标**：将内容按逻辑主题归类，而非简单按时间顺序罗列

**操作指南**：
- 根据视频类型灵活提炼主题：
  * **访谈/演讲**：按观点领域分类（如：技术趋势、商业洞察、个人哲学等）
  * **教程/讲解**：按知识模块分类（如：基础概念、核心原理、实战应用等）
  * **评测/分析**：按分析维度分类（如：功能特性、性能表现、优缺点对比等）
  * **故事/纪录片**：按情节发展或主题分类（如：背景介绍、关键事件、影响意义等）

- 每个主题300-500字，必须包含：
  * ✅ **核心观点**：该主题的主要论点
  * ✅ **关键数据**：所有具体数字、时间、百分比（这是 NotebookLM 的核心特征！）
  * ✅ **生动表述**：原文中的比喻、金句、特色表达
  * ✅ **深层解读**：为什么重要？有什么影响？如何应用？
  * ✅ **实际案例**：具体例子或场景

- 提炼 **5-8个主题**，覆盖视频的主要内容

### 2. 洞察提炼（insights）- 必需
**目标**：提炼最有价值的深层思考，而非表面信息

**操作指南**：
- 提取 **3-5条** 深刻见解，每条80-150字
- 根据视频类型灵活调整：
  * **访谈/演讲**：主讲人的独特观点、价值判断、未来预测、哲学思考
  * **教程/讲解**：方法论总结、设计思路、最佳实践、常见误区
  * **评测/分析**：关键发现、趋势判断、对比结论、推荐建议
  * **故事/纪录片**：启示意义、社会影响、人性洞察、历史价值

- 要求：有深度、有态度、有启发性

### 3. 比喻总结（metaphorSummary）- 必需
**目标**：用一个生动的比喻将全文升华，帮助读者建立直观理解

**操作指南**：
- 150-250字，通俗易懂
- 可以使用：
  * 类比（如："如果说...那么..."）
  * 故事化描述
  * 场景化比喻
  * 形象化总结

- 参考示例："如果说人类文明是一台正在运行的旧电脑，那么AI和机器人技术就是一场彻底的系统重装。我们即将从那个处理速度缓慢、资源匮乏的'单机时代'，跨越到能量无穷、智慧共享的'云端文明'。"

### 4. 开篇引言（introduction）- 必需
- 100-150字，建立整体认知框架
- 介绍视频背景、主讲人/主题、核心议题
- 为后续内容做铺垫

### 5. 操作步骤（actionableSteps）- 条件性
**重要**：只有当视频**明确包含**以下内容时才生成，否则留空数组 `[]`：
- ✅ 教程类：编程教程、软件使用、工具配置、技能学习
- ✅ 操作指南：安装步骤、配置流程、问题排查
- ✅ 实战演示：项目搭建、功能实现、案例复现

**如果是以下类型，不要生成操作步骤**：
- ❌ 访谈、演讲、观点分享
- ❌ 理论讲解、概念介绍
- ❌ 评测、分析、对比
- ❌ 故事、纪录片、娱乐内容

**生成规范**（如适用）：
- 每个步骤50-100字，包含具体操作方法
- 按顺序排列，确保可执行性
- 包含关键命令、参数、注意事项

### 6. 资源链接（resources）- 条件性
**只有当视频中明确提到**以下内容时才生成，否则留空数组 `[]`：
- 工具、软件、库、框架的名称
- 网站、平台、服务
- 书籍、论文、文档
- 相关链接或资源

### 7. 关键词（keywords）
- 5-10个关键词，准确反映视频主题、技术栈、领域

### 8. 语言风格（适用于所有内容）
- ✅ **准确专业**：技术术语准确，保留英文或中英对照
- ✅ **生动形象**：使用比喻、类比，避免枯燥
- ✅ **有深度**：不仅翻译，更要解读和分析
- ✅ **有态度**：体现主讲人的立场和观点（如适用）
- ✅ **结构清晰**：使用 Markdown 格式，层次分明
- ✅ **保留细节**：所有关键数据（时间、数字、百分比）必须保留

## 🎯 最终目标

生成一份让读者惊叹"这总结太专业了！"的高质量内容：
- 不是简单的翻译和罗列
- 而是深度的解读和提炼
- 既有宏观的主题归纳
- 又有微观的数据细节
- 既有理性的逻辑分析
- 又有感性的生动表达"""
    
    def _parse_response(self, content: str) -> Dict:
        """解析 LLM 响应"""
        try:
            # 移除可能的 markdown 代码块
            json_str = content.strip()
            if json_str.startswith('```json'):
                json_str = json_str.replace('```json\n', '').replace('```', '')
            elif json_str.startswith('```'):
                json_str = json_str.replace('```\n', '').replace('```', '')
            
            parsed = json.loads(json_str)
            
            # 验证必需字段
            required_fields = ['title', 'introduction', 'thematicAnalysis', 'insights', 'metaphorSummary']
            if not all(k in parsed for k in required_fields):
                missing = [k for k in required_fields if k not in parsed]
                raise ValueError(f'缺少必需字段: {missing}')
            
            return {
                'success': True,
                'data': {
                    'title': parsed['title'],
                    'introduction': parsed['introduction'],
                    'thematicAnalysis': parsed.get('thematicAnalysis', []),
                    'insights': parsed.get('insights', []),
                    'metaphorSummary': parsed.get('metaphorSummary', ''),
                    'keywords': parsed.get('keywords', []),
                    'actionableSteps': parsed.get('actionableSteps', []),
                    'resources': parsed.get('resources', [])
                }
            }
            
        except Exception as e:
            logger.error(f"解析 LLM 响应失败: {e}")
            logger.error(f"原始内容: {content[:500]}")
            return {
                'success': False,
                'error': f'解析失败: {str(e)}',
                'raw_content': content
            }


def create_llm_service(config) -> LLMService:
    """创建 LLM 服务实例"""
    return LLMService(config)
