# 凭据安全

## 本地配置

- 优先使用 `SALESMARTLY_API_KEY` / `SALESMARTLY_PROJECT_ID` 环境变量，或使用被 Git 忽略的 `api-key.json`。
- 多项目配置使用 `api-key-<project>.json`；这类文件与 `.env`、`.env.*` 都不应提交。模板 `api-key.json.example` / `.env.example` 可以提交，内容只能使用占位符。
- 在本机将凭据文件权限限制为 `600`。不要把密钥、含密钥的签名字符串、真实 `External-Sign` 或 Webhook Token 放进代码、文档、测试数据和日志。
- 保持 HTTPS 证书及主机名验证开启。

## 提交前检查

```bash
python3 -m unittest discover -s tests -p 'test_credential_hygiene.py' -v
```

GitHub Actions 在推送及 Pull Request 时执行同一检查。检查只报告文件和行号，不输出凭据。
这些针对性的规则用于发现常见密钥赋值、真实签名、Webhook Token 和已知泄露值，不能替代全面的密钥扫描或人工审查，也不证明 Git 历史已经清理。
仓库管理员应同时启用 GitHub Secret Scanning 和 Push Protection，并配置适合业务 Token 格式的规则。

## 发生泄露时

1. 立即在服务端吊销旧 Token。删除代码、隐藏仓库或合并此类修复均不能使已泄露的 Token 失效。
2. 保留并审计服务端调用日志，核对请求时间、来源 IP、端点、分页行为和 `request_id`。不要把包含客户数据或凭据的日志附在公开 Issue/PR 中。
3. 仅给必要集成签发新 Token，通过环境变量或受控密钥存储分发；逐一迁移消费者并验证旧 Token 已被拒绝。
4. 清理当前文件与所有受影响 Git 分支/标签。历史重写会改变提交 ID，应先备份并与维护者协调，再执行有明确范围的推送，避免覆盖他人新提交。
5. 检查 Fork、缓存、发布包和其他副本；必要时联系 GitHub 支持清理敏感数据。历史重写无法收回已经被复制的凭据，因此必须先吊销。

本仓库仅包含 API 客户端，Token 吊销、权限隔离、调用审计及服务端签名防重放需要由服务端或账户管理员完成。
