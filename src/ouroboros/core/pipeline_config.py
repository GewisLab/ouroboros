"""Pipeline 配置 Pydantic 模型

定义管道步骤和配置的 Pydantic 数据模型。
"""

from typing import List, Dict, Any, Optional, Union
from pydantic import BaseModel, Field, field_validator
from pathlib import Path


class LoadStepParams(BaseModel):
    """加载步骤参数"""
    format: str = Field(..., description="数据格式，如 'coco', 'yolo', 'alpaca'")
    path: str = Field(..., description="数据路径")
    options: Dict[str, Any] = Field(default_factory=dict, description="额外选项")


class FilterStepParams(BaseModel):
    """过滤步骤参数"""
    type: str = Field(default="category", description="过滤类型: category, label, area")
    expression: Optional[str] = Field(default=None, description="过滤表达式")
    categories: Optional[List[str]] = Field(default=None, description="要保留的类别列表")
    labels: Optional[List[str]] = Field(default=None, description="要保留的标签列表")
    min_area: Optional[float] = Field(default=None, description="最小面积阈值")
    max_area: Optional[float] = Field(default=None, description="最大面积阈值")


class TransformStepParams(BaseModel):
    """转换步骤参数"""
    type: str = Field(..., description="转换类型: map_category, resize, normalize")
    mapping: Optional[Dict[str, int]] = Field(default=None, description="类别映射")
    new_width: Optional[int] = Field(default=None, description="新宽度")
    new_height: Optional[int] = Field(default=None, description="新高度")


class SaveStepParams(BaseModel):
    """保存步骤参数"""
    format: str = Field(..., description="输出格式")
    path: str = Field(..., description="输出路径")
    options: Dict[str, Any] = Field(default_factory=dict, description="额外选项")


class PipelineStep(BaseModel):
    """管道步骤

    支持的动作类型：
    - load: 加载数据
    - filter: 过滤数据
    - transform: 转换数据
    - save: 保存数据
    """

    name: str = Field(..., description="步骤名称")
    action: str = Field(..., description="动作类型: load, filter, transform, save")
    params: Union[LoadStepParams, FilterStepParams, TransformStepParams, SaveStepParams, Dict[str, Any]]

    @field_validator("action")
    @classmethod
    def validate_action(cls, v: str) -> str:
        valid_actions = {"load", "filter", "transform", "save"}
        if v not in valid_actions:
            raise ValueError(f"action 必须是 {valid_actions} 之一，实际为 {v}")
        return v

    def get_params_dict(self) -> Dict[str, Any]:
        """获取参数字典"""
        if isinstance(self.params, dict):
            return self.params
        return self.params.model_dump()


class PipelineConfig(BaseModel):
    """管道配置

    定义完整的数据处理管道。
    """

    version: str = Field(default="1.0", description="配置版本")
    name: str = Field(default="pipeline", description="管道名称")
    description: Optional[str] = Field(default=None, description="管道描述")
    steps: List[PipelineStep] = Field(..., description="管道步骤列表")

    @field_validator("version")
    @classmethod
    def validate_version(cls, v: str) -> str:
        if v not in ["1.0"]:
            raise ValueError(f"不支持的版本 {v}，仅支持 1.0")
        return v

    def get_step(self, name: str) -> Optional[PipelineStep]:
        """根据名称获取步骤"""
        for step in self.steps:
            if step.name == name:
                return step
        return None

    def get_steps_by_action(self, action: str) -> List[PipelineStep]:
        """获取指定动作的所有步骤"""
        return [step for step in self.steps if step.action == action]

    def validate_steps(self) -> List[str]:
        """验证步骤配置

        Returns:
            错误列表，如果为空则验证通过
        """
        errors = []

        if not self.steps:
            errors.append("管道必须至少包含一个步骤")
            return errors

        has_load = any(step.action == "load" for step in self.steps)
        has_save = any(step.action == "save" for step in self.steps)

        if not has_load:
            errors.append("管道必须包含至少一个 load 步骤")
        if not has_save:
            errors.append("管道必须包含至少一个 save 步骤")

        for i, step in enumerate(self.steps):
            if step.action == "load":
                params = step.get_params_dict()
                if "format" not in params:
                    errors.append(f"步骤 '{step.name}' 缺少 'format' 参数")
                if "path" not in params:
                    errors.append(f"步骤 '{step.name}' 缺少 'path' 参数")

            if step.action == "save":
                params = step.get_params_dict()
                if "format" not in params:
                    errors.append(f"步骤 '{step.name}' 缺少 'format' 参数")
                if "path" not in params:
                    errors.append(f"步骤 '{step.name}' 缺少 'path' 参数")

        step_names = [step.name for step in self.steps]
        if len(step_names) != len(set(step_names)):
            errors.append("步骤名称必须唯一")

        return errors


def load_pipeline_config(path: Union[str, Path]) -> PipelineConfig:
    """从 YAML 文件加载管道配置

    Args:
        path: 配置文件路径

    Returns:
        PipelineConfig 对象

    Raises:
        FileNotFoundError: 配置文件不存在
        ValueError: 配置格式错误
    """
    import yaml

    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"配置文件不存在: {path}")

    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    if not data:
        raise ValueError("配置文件为空")

    return PipelineConfig(**data)


def create_pipeline_config(
    name: str,
    steps: List[Dict[str, Any]],
    version: str = "1.0",
    description: Optional[str] = None,
) -> PipelineConfig:
    """创建管道配置

    Args:
        name: 管道名称
        steps: 步骤列表
        version: 配置版本
        description: 管道描述

    Returns:
        PipelineConfig 对象
    """
    config_data = {
        "version": version,
        "name": name,
        "description": description,
        "steps": steps,
    }
    return PipelineConfig(**config_data)
