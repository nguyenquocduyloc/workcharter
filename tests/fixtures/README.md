# Legacy Copier template

`pre-independence-template.tar.gz` contains the original Copier configuration and template from
`c47bf017326df551c23ce63babceba261480391c`, before the role-and-alias rule. The migration test
uses this snapshot offline and applies the current template with Copier. The archive contains no
project records or generated user data.

Reproduce with:

```sh
git archive --format=tar.gz --output=tests/fixtures/pre-independence-template.tar.gz c47bf017326df551c23ce63babceba261480391c copier.yml template
```

SHA-256: `ad24c9bc529a3a44f9215fa3307f206f6cc642c820e134c246fa43b7030e60b1`
