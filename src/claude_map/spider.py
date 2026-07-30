import logging
from datetime import UTC, datetime

from claude_map.models import CapturedResponse

USER_AGENT = "ClaudeCodeKnowledgeMap/0.1 (+local educational corpus)"


def run_scrapling(target_urls: tuple[str, ...]) -> list[CapturedResponse]:
    from scrapling.spiders import Request, Response, Spider

    class ClaudeDocsSpider(Spider):
        name = "claude-docs"
        allowed_domains = {"code.claude.com"}
        robots_txt_obey = True
        concurrent_requests = 4
        download_delay = 0.25
        max_blocked_retries = 3
        logging_level = logging.INFO

        async def start_requests(self):
            for url in self.start_urls:
                yield Request(
                    url,
                    sid=self._session_manager.default_session_id,
                    headers={"user-agent": USER_AGENT, "accept-language": "ko-KR,ko;q=0.9"},
                )

        async def parse(self, response: Response):
            content_type = str(response.headers.get("content-type", ""))
            body = response.body.decode("utf-8", errors="replace")
            captured = CapturedResponse.from_body(
                url=str(response.url),
                status=response.status,
                content_type=content_type,
                body=body,
                fetched_at=datetime.now(UTC).isoformat().replace("+00:00", "Z"),
            )
            yield captured.model_dump(mode="json")

    spider = ClaudeDocsSpider()
    spider.start_urls = list(target_urls)
    result = spider.start()
    return [CapturedResponse.model_validate(item) for item in result.items]
