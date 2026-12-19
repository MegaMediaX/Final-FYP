#pragma once
#include <cstddef>
enum mbedtls_md_type_t { MBEDTLS_MD_SHA256 }; struct mbedtls_md_info_t;
const mbedtls_md_info_t *mbedtls_md_info_from_type(mbedtls_md_type_t);
int mbedtls_md_hmac(const mbedtls_md_info_t *, const unsigned char *, size_t, const unsigned char *, size_t, unsigned char *);
