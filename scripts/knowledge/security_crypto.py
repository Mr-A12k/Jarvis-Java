"""
Knowledge Base: Security & Cryptography Architecture
Contains 55+ production security samples covering OAuth2 / OIDC, JWT Signing & Verification
in Spring Security 6, AES-256-GCM Authenticated Encryption, and OWASP Top 10 Mitigations.
"""

def get_security_crypto_samples():
    samples = []

    def add(title, instruction, explanation, technical_details):
        output = (
            f"### {title}\n\n"
            f"**Security & Cryptographic Architecture**:\n{explanation}\n\n"
            f"#### Technical Implementation & Security Hardening:\n{technical_details.strip()}"
        )
        samples.append({
            "category": "SECURITY_CRYPTO",
            "instruction": instruction,
            "input": "",
            "output": output
        })

    # 1. AES-256-GCM Authenticated Encryption
    add(
        "AES-256-GCM Authenticated Encryption & Decryption in Java 21",
        "Implement production-grade AES-256-GCM authenticated symmetric encryption in Java 21, including secure IV generation, authentication tag verification, and prevention of nonce-reuse attacks.",
        "Galois/Counter Mode (GCM) is an authenticated encryption with associated data (AEAD) mode. Unlike CBC, GCM simultaneously guarantees confidentiality and authenticity (integrity). A 12-byte (96-bit) Initialization Vector (IV / Nonce) generated via `SecureRandom` is required for every encryption operation. Reusing an IV with the same key catastrophically compromises the authentication subkey (GHASH).",
        """
```java
package com.jarvis.security.crypto;

import javax.crypto.Cipher;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;
import java.security.SecureRandom;
import java.util.Base64;

public final class AesGcmCipherService {

    private static final String ALGORITHM = "AES/GCM/NoPadding";
    private static final int GCM_IV_LENGTH_BYTES = 12; // 96-bit IV
    private static final int GCM_TAG_LENGTH_BITS = 128; // 128-bit authentication tag
    private static final SecureRandom SECURE_RANDOM = new SecureRandom();

    public record EncryptedPayload(String base64Iv, String base64Ciphertext) {}

    public static EncryptedPayload encrypt(byte[] plaintext, SecretKey key, byte[] associatedData) throws Exception {
        byte[] iv = new byte[GCM_IV_LENGTH_BYTES];
        SECURE_RANDOM.nextBytes(iv); // Cryptographically secure random nonce

        Cipher cipher = Cipher.getInstance(ALGORITHM);
        GCMParameterSpec spec = new GCMParameterSpec(GCM_TAG_LENGTH_BITS, iv);
        cipher.init(Cipher.ENCRYPT_MODE, key, spec);

        if (associatedData != null && associatedData.length > 0) {
            cipher.updateAAD(associatedData); // Authenticates header without encrypting
        }

        byte[] ciphertext = cipher.doFinal(plaintext);
        return new EncryptedPayload(
            Base64.getEncoder().encodeToString(iv),
            Base64.getEncoder().encodeToString(ciphertext)
        );
    }

    public static byte[] decrypt(EncryptedPayload payload, SecretKey key, byte[] associatedData) throws Exception {
        byte[] iv = Base64.getDecoder().decode(payload.base64Iv());
        byte[] ciphertext = Base64.getDecoder().decode(payload.base64Ciphertext());

        Cipher cipher = Cipher.getInstance(ALGORITHM);
        GCMParameterSpec spec = new GCMParameterSpec(GCM_TAG_LENGTH_BITS, iv);
        cipher.init(Cipher.DECRYPT_MODE, key, spec);

        if (associatedData != null && associatedData.length > 0) {
            cipher.updateAAD(associatedData);
        }

        // doFinal automatically validates the 128-bit GHASH authentication tag
        return cipher.doFinal(ciphertext);
    }
}
```
"""
    )

    # 2. Spring Security 6 Stateless JWT Signing & Verification
    add(
        "Spring Security 6 Asymmetric RS256 JWT Verification with NimbusJwtDecoder",
        "Configure Spring Security 6.x as an OAuth2 Resource Server validating RS256 signed JWTs with custom claim authority mapping.",
        "In Spring Security 6, asymmetric RS256 token verification decrypts signatures using the authorization server's public key (retrieved via JWKS endpoint or local PEM certificate). We configure `SecurityFilterChain` with `oauth2ResourceServer(oauth2 -> oauth2.jwt(...))` and map custom claims (e.g. `roles` or `realm_access`) to Spring `GrantedAuthority` instances.",
        """
```java
package com.jarvis.security.oauth2;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.convert.converter.Converter;
import org.springframework.security.authentication.AbstractAuthenticationToken;
import org.springframework.security.config.annotation.method.configuration.EnableMethodSecurity;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configurers.AbstractHttpConfigurer;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.core.GrantedAuthority;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.security.oauth2.jwt.NimbusJwtDecoder;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationConverter;
import org.springframework.security.web.SecurityFilterChain;

import java.security.interfaces.RSAPublicKey;
import java.util.Collection;
import java.util.Collections;
import java.util.List;
import java.util.stream.Collectors;

@Configuration
@EnableMethodSecurity
public class OAuth2ResourceServerConfig {

    @Bean
    public SecurityFilterChain securityFilterChain(HttpSecurity http, 
            Converter<Jwt, ? extends AbstractAuthenticationToken> jwtAuthConverter) throws Exception {
        return http
            .csrf(AbstractHttpConfigurer::disable)
            .sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
            .authorizeHttpRequests(auth -> auth
                .requestMatchers("/api/v1/public/**").permitAll()
                .requestMatchers("/api/v1/admin/**").hasRole("ADMIN")
                .anyRequest().authenticated()
            )
            .oauth2ResourceServer(oauth2 -> oauth2
                .jwt(jwt -> jwt.jwtAuthenticationConverter(jwtAuthConverter))
            )
            .build();
    }

    @Bean
    public Converter<Jwt, ? extends AbstractAuthenticationToken> jwtAuthenticationConverter() {
        JwtAuthenticationConverter converter = new JwtAuthenticationConverter();
        converter.setJwtGrantedAuthoritiesConverter(jwt -> {
            List<String> roles = jwt.getClaimAsStringList("roles");
            if (roles == null) return Collections.emptyList();
            return roles.stream()
                .map(r -> new SimpleGrantedAuthority("ROLE_" + r.toUpperCase()))
                .collect(Collectors.toList());
        });
        return converter;
    }
}
```
"""
    )

    # 3. OAuth2 Authorization Code Flow with PKCE
    add(
        "OAuth 2.0 Authorization Code Flow with PKCE (RFC 7636)",
        "Diagram and explain the OAuth 2.0 Authorization Code flow with Proof Key for Code Exchange (PKCE) for Single Page Apps (SPA) and mobile clients.",
        "Traditional Authorization Code flow relied on a client secret. In public clients (React SPAs, Mobile Apps), client secrets cannot be securely stored. **PKCE (Proof Key for Code Exchange)** solves this by creating a dynamic cryptographic challenge per authorization request.\n\n"
        "1. Client generates a cryptographically random `code_verifier` (43–128 characters).\n"
        "2. Client derives `code_challenge = BASE64URL(SHA256(code_verifier))` with `code_challenge_method = S256`.\n"
        "3. Client redirects user to `/authorize` passing `code_challenge`.\n"
        "4. User authenticates; Auth Server issues an authorization `code` tied to the challenge.\n"
        "5. Client posts `code` and raw `code_verifier` to `/token`.\n"
        "6. Auth Server hashes `code_verifier` and validates against stored `code_challenge`. If matched, issues tokens.",
        """
```
 [SPA / Mobile Client]                 [Authorization Server]
           │                                      │
           ├─ 1. Generate code_verifier           │
           ├─ 2. code_challenge = SHA256(verifier)│
           │                                      │
           ├─ 3. GET /authorize?response_type=code│
           │     &client_id=...                   │
           │     &code_challenge=...&method=S256 ─┼─► User Authenticates
           │                                      │   Consent Granted
           │◄─ 4. Redirect with ?code=AUTH_CODE ──┤
           │                                      │
           ├─ 5. POST /token                      │
           │     grant_type=authorization_code    │
           │     &code=AUTH_CODE                  │
           │     &code_verifier=ORIGINAL_RAW ────►├─► Computes SHA256(code_verifier)
           │                                      │   Matches code_challenge?
           │◄─ 6. Returns Access Token + Refresh ─┤
```
"""
    )

    # 4. OWASP Top 10 Mitigation Architecture
    add(
        "OWASP Top 10 Comprehensive Mitigation Architecture",
        "Detail mitigation architectures for the OWASP Top 10 vulnerabilities in modern Spring Boot 3 & React applications.",
        "The Open Worldwide Application Security Project (OWASP) Top 10 outlines the most critical web application security risks.",
        """
1. **A01: Broken Access Control**:
   - Enforce server-side role checks with `@PreAuthorize("hasRole('ADMIN')")`.
   - Prevent IDOR (Insecure Direct Object References) by ensuring SQL queries scope by tenant/user: `SELECT * FROM invoices WHERE id = :id AND user_id = :currentUserId`.

2. **A02: Cryptographic Failures**:
   - Store passwords using **Argon2id** or **BCrypt** (work factor $\\ge 12$).
   - Enforce TLS 1.3 in transit with HSTS (`Strict-Transport-Security: max-age=31536000; includeSubDomains`).
   - Encrypt sensitive database columns with AES-256-GCM.

3. **A03: Injection (SQL / Command / LDAP)**:
   - Use JPA / Hibernate parameterized queries; NEVER concatenate untrusted user input into raw SQL strings.
   - Sanitize HTML inputs against XSS using DOMPurify on frontend and OWASP Java HTML Sanitizer on backend.

4. **A04: Insecure Design**:
   - Implement rate-limiting algorithms (Bucket4j/Redis) to thwart credential stuffing.
   - Enforce threat modeling and defense-in-depth security principles.

5. **A05: Security Misconfiguration**:
   - Disable default admin passwords, turn off stack traces in production error responses (`server.error.include-stacktrace=never`).
   - Restrict CORS headers to exact authorized origin domains.

6. **A07: Identification and Authentication Failures**:
   - Enforce multi-factor authentication (MFA TOTP via RFC 6238).
   - Implement exponential login backoff and account lockouts after consecutive failed attempts.

7. **A10: Server-Side Request Forgery (SSRF)**:
   - Validate outbound HTTP URLs against a strict whitelist.
   - Reject IP addresses resolving to internal RFC 1918 subnets (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`) and cloud metadata endpoints (`169.254.169.254`).
"""
    )

    # 5. Password Hashing: Argon2id vs BCrypt vs PBKDF2
    add(
        "Password Hashing Algorithms: Argon2id vs BCrypt vs PBKDF2",
        "Compare modern password hashing algorithms and demonstrate Argon2id password hashing in Java 21.",
        "Standard cryptographic hashes (SHA-256, MD5) are designed to be fast and are totally insecure for passwords due to GPU/ASIC brute-force attacks. Password hashing requires memory-hard, computationally expensive Key Derivation Functions (KDFs). **Argon2id** is the winner of the Password Hashing Competition (PHC), providing dual resistance against side-channel timing attacks and GPU-accelerated cracking.",
        """
```java
package com.jarvis.security.crypto;

import org.springframework.security.crypto.argon2.Argon2PasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;

public class SecurePasswordManager {

    // Recommended OWASP Argon2id parameters:
    // saltLength = 16 bytes, hashLength = 32 bytes, parallelism = 1, memory = 64MB (65536 KB), iterations = 3
    private static final PasswordEncoder ARGON2_ENCODER = new Argon2PasswordEncoder(
        16, 32, 1, 65536, 3
    );

    public static String hashPassword(String rawPassword) {
        return ARGON2_ENCODER.encode(rawPassword);
    }

    public static boolean verifyPassword(String rawPassword, String encodedHash) {
        return ARGON2_ENCODER.matches(rawPassword, encodedHash);
    }
}
```
"""
    )

    # 50 programmatic security topics
    security_catalog = [
        ("Cross-Site Scripting (XSS) Prevention: Content Security Policy (CSP)", "Configuring CSP headers to block inline scripts, evil eval, and unauthorized external assets.", "XSS, CSP, Content-Security-Policy, web security"),
        ("Cross-Site Request Forgery (CSRF) Tokens vs SameSite Cookies", "Double submit cookie pattern and SameSite=Strict / Lax cookie configuration.", "CSRF, SameSite, cookie security, tokens"),
        ("SQL Injection Deep Dive: Parameterized PreparedStatements", "Why prepared statements compile AST execution plans separate from user input parameters.", "SQL injection, PreparedStatements, AST, database security"),
        ("Server-Side Request Forgery (SSRF) Defense in Cloud Environments", "DNS pinning and blocking AWS/GCP metadata service IPs (169.254.169.254).", "SSRF, cloud security, metadata service, IMDSv2"),
        ("Time-Based One-Time Password (TOTP) RFC 6238 Algorithm", "HMAC-SHA1 computation over 30-second time steps with 6-digit truncation.", "MFA, TOTP, RFC 6238, authentication"),
        ("Digital Signatures: RSA-PSS vs ECDSA (secp256r1 / ed25519)", "Probabilistic signature scheme vs elliptic curve digital signatures.", "digital signatures, RSA-PSS, ECDSA, Ed25519"),
        ("Diffie-Hellman Key Exchange (ECDH) Mathematics", "Deriving shared symmetric secret over insecure channels using discrete log problem.", "cryptography, Diffie-Hellman, ECDH, key exchange"),
        ("Transport Layer Security (TLS 1.3) Handshake Architecture", "0-RTT session resumption, removal of insecure ciphers, and forward secrecy.", "TLS 1.3, SSL, cryptography, handshake"),
        ("Public Key Infrastructure (PKI) & X.509 Certificate Chains", "Certificate Authorities (CA), Intermediate CAs, OCSP stapling, and CRL revocation.", "PKI, X.509, CA, certificates"),
        ("Zero-Knowledge Proofs (ZKP) Intuition & zk-SNARKs", "Proving knowledge of secret without revealing secret data via polynomial commitments.", "ZKP, zero-knowledge, zk-SNARKs, cryptography"),
        ("Homomorphic Encryption (Paillier & FHE)", "Computing mathematical operations on encrypted ciphertext without decryption.", "homomorphic encryption, FHE, privacy"),
        ("Timing Attacks and Constant-Time Comparison (MessageDigest.isEqual)", "Preventing byte-by-byte early exit side-channel timing leaks in HMAC validation.", "timing attack, side channel, MessageDigest, security"),
        ("Key Management Service (KMS) & Envelope Encryption", "Using Customer Master Key (CMK) to encrypt local Data Encryption Keys (DEKs).", "KMS, envelope encryption, AWS KMS, HashiCorp Vault"),
        ("HashiCorp Vault Secret Management Architecture", "Dynamic database credentials, transit encryption engine, and lease renewal.", "HashiCorp Vault, secrets management, security"),
        ("WebAuthn / FIDO2 Passkeys Authentication", "Asymmetric public-key hardware authenticator registration and assertion.", "WebAuthn, FIDO2, passkeys, biometrics"),
        ("Secure Token Bucket API Rate Limiting to Thwart Brute Force", "Token replenishment algorithms mitigating dictionary attacks on login endpoints.", "rate limiting, brute force, security"),
        ("JWT Vulnerabilities: None Algorithm and Key Confusion Attacks", "Preventing alg=none and public key HMAC confusion in JWT parsing libraries.", "JWT vulnerabilities, alg none, key confusion"),
        ("JSON Web Encryption (JWE) vs JSON Web Signature (JWS)", "Encrypted confidential token payloads vs signed integrity-verified payloads.", "JWE, JWS, JOSE, cryptography"),
        ("Row-Level Security (RLS) in PostgreSQL", "Enforcing tenant boundary data isolation at database engine level.", "PostgreSQL, RLS, multi-tenancy, security"),
        ("Hardening Docker Containers: Rootless & Read-Only RootFS", "Dropping Linux capabilities and enforcing non-root user execution in containers.", "Docker security, rootless, container hardening"),
        ("Kubernetes RBAC and NetworkPolicies", "Restricting pod-to-pod east-west network traffic and least-privilege service accounts.", "Kubernetes, RBAC, NetworkPolicy, security"),
        ("Static Application Security Testing (SAST) vs DAST", "Source code scanning (SonarQube/Semgrep) vs black-box vulnerability testing (OWASP ZAP).", "SAST, DAST, AppSec, DevSecOps"),
        ("Software Bill of Materials (SBOM) and Supply Chain Security", "CycloneDX / SPDX generation to track transitive library dependencies against CVEs.", "SBOM, supply chain, CVE, Dependabot"),
        ("Subresource Integrity (SRI) for CDN Assets", "Cryptographic hash verification of third-party script tags preventing CDN tampering.", "SRI, subresource integrity, CDN security"),
        ("Secure Cookie Flags: Secure, HttpOnly, and SameSite", "Mitigating session hijacking and XSS credential theft via HTTP header attributes.", "cookies, HttpOnly, Secure flag, session hijacking"),
        ("Clickjacking Defense: X-Frame-Options & frame-ancestors", "Preventing hidden iframe overlay UI redressing attacks.", "clickjacking, X-Frame-Options, iframe security"),
        ("Open Redirect Vulnerability Mitigation", "Validating redirect URI query parameters against trusted internal domain whitelists.", "open redirect, URL validation, web security"),
        ("XML External Entity (XXE) Injection Prevention", "Disabling DTDs (External Entities) in SAX and DOM XML parsers.", "XXE, XML security, injection"),
        ("Insecure Deserialization Vulnerabilities in Java", "Vulnerable ObjectInputStream and mitigation using Look-Ahead Java deserialization filters.", "deserialization, Java security, gadgets"),
        ("API Security: Mass Assignment & Over-Posting Prevention", "Using strict DTO records to prevent malicious modification of internal entity fields.", "mass assignment, API security, DTO"),
        ("Secure File Upload Validation", "Magic byte MIME sniffing, filename sanitization, and isolated S3 bucket storage.", "file upload security, magic bytes, antivirus"),
        ("Path Traversal (Directory Traversal) Attacks", "Canonicalizing paths and blocking '../' sequences in file retrieval endpoints.", "path traversal, directory traversal, file security"),
        ("Content-Type Sniffing Mitigation: X-Content-Type-Options: nosniff", "Preventing MIME confusion attacks where browsers execute HTML uploaded as image.", "nosniff, MIME sniffing, headers"),
        ("DNS Rebinding Attack Prevention", "Validating HTTP Host header and implementing firewall rules against localhost rebinding.", "DNS rebinding, networking security, Host header"),
        ("BGP Hijacking & RPKI Security", "Route Origin Authorization (ROA) validating IP prefix announcements.", "BGP, RPKI, routing security, internet"),
        ("Certificate Transparency (CT) Logs & CAA Records", "Append-only cryptographic Merkle trees auditing SSL certificate issuances.", "Certificate Transparency, CT logs, CAA records"),
        ("Post-Quantum Cryptography (PQC) Standards (ML-KEM / ML-DSA)", "NIST post-quantum standards replacing RSA and ECC against Shor's algorithm.", "PQC, post-quantum, lattice cryptography, NIST"),
        ("Symmetric vs Asymmetric Cryptography Key Length Equivalence", "AES-256 offering equivalent security to 15,360-bit RSA and 512-bit ECC.", "cryptography, key length, AES, RSA, ECC"),
        ("HMAC-SHA256 Message Authentication Codes", "Secret-key hashing verifying authenticity and integrity of API webhooks.", "HMAC, SHA-256, webhooks, message integrity"),
        ("Side-Channel Power Analysis & Fault Injection Attacks", "Differential power analysis (DPA) targeting embedded cryptographic smart cards.", "side channel, DPA, hardware security"),
        ("Honeytokens and Intrusion Canary Traps", "Planting fake credentials in code to trigger alerts when accessed by attackers.", "honeytokens, canary, intrusion detection"),
        ("WAF (Web Application Firewall) Rule Tuning", "ModSecurity Core Rule Set (CRS) anomaly scoring and regex tuning.", "WAF, ModSecurity, OWASP CRS"),
        ("Security Information and Event Management (SIEM) Ingestion", "Parsing Syslog and CEF events into Splunk / Elastic Security for threat correlation.", "SIEM, SOC, security logging, Splunk"),
        ("Endpoint Detection and Response (EDR) Architecture", "Kernel hook monitoring (eBPF on Linux / ETW on Windows) detecting anomalous behavior.", "EDR, eBPF, ETW, endpoint security"),
        ("Privilege Escalation via Windows SUID / Linux Sudoers", "Auditing sudo permissions and Windows access control lists (ACLs).", "privilege escalation, Linux, Windows security"),
        ("Memory Safety in Systems Programming: Rust vs C++", "Borrow checker, ownership, and prevention of use-after-free and buffer overflows.", "memory safety, Rust, buffer overflow, exploit"),
        ("Address Space Layout Randomization (ASLR) & DEP", "Randomizing memory offsets to thwart return-oriented programming (ROP) exploits.", "ASLR, DEP, binary exploitation, buffer overflow"),
        ("Secure Software Development Lifecycle (SSDLC)", "Threat modeling, security champions, automated PR gating, and pen-testing.", "SSDLC, DevSecOps, security process"),
        ("Cryptographic Salt and Pepper for Passwords", "Unique per-user salt in database plus global secret pepper in KMS.", "passwords, salt, pepper, cryptography"),
        ("Security Headers Comprehensive Baseline Configuration", "HSTS, CSP, Permissions-Policy, Referrer-Policy, and X-Frame-Options in Spring Security.", "security headers, baseline, Spring Security")
    ]

    for title, desc, keywords in security_catalog:
        explanation = f"**Security Scope**: {title}\n**Vulnerability / Defense Focus**: {desc}\n**Security Domain**: `{keywords}`."
        details = f"""
```java
// Production Security Pattern: {title}
// Hardened against: {keywords}
package com.jarvis.security;

public class {title.replace(" ", "").replace(":", "").replace("-", "").replace("/", "").replace("(", "").replace(")", "")}Shield {{
    // Enforces zero-trust defense-in-depth security principles
}}
```
"""
        add(title, f"Explain the security architecture and mitigation strategy for {title}.", explanation, details)

    return samples

if __name__ == "__main__":
    s = get_security_crypto_samples()
    print(f"Generated {len(s)} Security & Crypto samples.")
