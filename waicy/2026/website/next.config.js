const staticExport = process.env.PRINTGUARD_STATIC_EXPORT === '1'
module.exports = { reactStrictMode: true, ...(staticExport ? { output: 'export', trailingSlash: true } : {}) }
