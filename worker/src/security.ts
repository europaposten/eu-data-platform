import { textResponse } from "./http";

const SECURITY_TXT = [
  "Contact: mailto:silasgraso@gmail.com",
  "Expires: 2027-12-31T23:59:59.000Z",
  "Preferred-Languages: en, da",
  "Canonical: https://api.europaposten.dk/.well-known/security.txt",
  "Policy: https://github.com/europaposten/eu-data-platform/blob/main/SECURITY.md",
  "",
].join("\n");

export function handleSecurityTxt(): Response {
  return textResponse(SECURITY_TXT, 200, {
    license: "Apache-2.0",
    source: "eu-data-api",
    plan: "public",
    cacheControl: "public, max-age=86400",
    contentType: "text/plain; charset=utf-8",
  });
}
