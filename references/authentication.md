# SaleSmartly API 认证说明

## 🔐 签名规则

根据 [官方文档](https://help.salesmartly.com/docs/obtain-instructions-for-the-header-parameter-of-api)：

### 签名步骤

1. **Token 放在最前面**
2. **其他参数按字母顺序排序**（A-Z）
3. **用 `&` 连接** 所有参数（格式：`key=value`）
4. **MD5 加密**（32 位小写）

### Python 实现

```python
import hashlib
import os

api_key = os.environ["SALESMARTLY_API_KEY"]
params = {
    "project_id": os.environ["SALESMARTLY_PROJECT_ID"],
    "page": "1",
    "page_size": "5",
    "updated_time": '{"start":1770540602,"end":1773132602}'
}

# 1. 参数按字母排序
sorted_params = sorted(params.items(), key=lambda x: x[0])

# 2. Token 放最前面，用 & 连接
sign_parts = [api_key]
for k, v in sorted_params:
    sign_parts.append(f"{k}={v}")
sign_str = "&".join(sign_parts)

# 3. MD5 加密（32 位小写）
sign = hashlib.md5(sign_str.encode()).hexdigest()
# 仅在请求头中使用 sign，不要输出到日志或提交到仓库。
```

### 示例

```
签名字符串：<your_api_key>&page=1&page_size=5&project_id=<your_project_id>&updated_time={"start":1770540602,"end":1773132602}
MD5 签名：<computed_signature>
```

## 📡 请求头

```http
GET /api/v2/get-contact-list?project_id=<your_project_id>&updated_time=...&page=1&page_size=5 HTTP/1.1
Host: developer.salesmartly.com
Content-Type: application/json
User-Agent: SaleSmartly-Agent/1.0
External-Sign: <computed_signature>
```

## 🔑 配置方式

### 方式 1：配置文件

```json
{
  "apiKey": "your_api_key",
  "projectId": "your_project_id"
}
```

### 方式 2：环境变量

```bash
export SALESMARTLY_API_KEY="your_api_key"
export SALESMARTLY_PROJECT_ID="your_project_id"
```

## ⚠️ 注意事项

1. **API 域名**: `https://developer.salesmartly.com`
2. **Token 安全**: 不要泄露 API Key
3. **SSL 证书**: 保持证书与主机名验证开启；证书问题应修复信任链，不要跳过验证。
4. **签名安全**: 签名也可能被重放，不要在示例、日志或错误报告中记录真实签名。
5. **凭据泄露**: 立即在服务端吊销旧 Token 并检查调用日志；只修改文档不能使已泄露凭据失效。详见 [安全说明](../SECURITY.md)。
