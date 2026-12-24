export default {

    server: {

        host: "127.0.0.1",

        port: 5500,

        strictPort: true,

        proxy: {

            "/api": {

                target: "http://127.0.0.1:8001",

                changeOrigin: true,

                rewrite: path =>
                    path.replace(/^\/api/, "")

            }

        }

    }

};