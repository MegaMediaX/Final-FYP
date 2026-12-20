#pragma once
#include <openssl/evp.h>
#include <openssl/hmac.h>
#define MBEDTLS_MD_SHA256 0
typedef void mbedtls_md_info_t;
inline const mbedtls_md_info_t* mbedtls_md_info_from_type(int) { return EVP_sha256(); }
inline int mbedtls_md_hmac(const mbedtls_md_info_t* md, const unsigned char* k, size_t kl, const unsigned char* m, size_t ml, unsigned char* out) {
  return HMAC((const EVP_MD*)md, k, (int)kl, m, ml, out, nullptr) ? 0 : -1;
}
