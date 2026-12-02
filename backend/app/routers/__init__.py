"""业务路由汇总：所有模块共用一套资源路由，由领域服务完成分派。"""
from __future__ import annotations

from app.routers import cooperation_delivery, resource, cross_module

# 固定前缀的合作项目交付路由先注册，再注册含 /api/{module} 的通用资源路由。
ROUTERS = [cooperation_delivery, resource, cross_module]
