const path = require("path");
const { WebpackManifestPlugin } = require("webpack-manifest-plugin");

module.exports = {
  entry: "./src/index.js",
  output: {
    path: path.resolve(__dirname, "../../app/static/sat_tracker/webpack"),
    filename: "main.bundle_[chunkhash].js",
    clean: true,
    publicPath: "",
  },
  stats: { colors: true },
  mode: "production",
  devtool: "source-map",
  optimization: {
    splitChunks: {
      chunks: "all",
      filename: "vendors.bundle_[chunkhash].js",
    },
  },
  plugins: [new WebpackManifestPlugin()],
  module: {
    rules: [
      {
        test: /\.js$/,
        exclude: /node_modules/,
        use: {
          loader: "babel-loader",
          options: {
            presets: [["@babel/preset-env", { targets: "> 0.5%, not dead" }]],
          },
        },
      },
      /* Leaflet imports its own CSS and images — handle them */
      {
        test: /\.css$/,
        use: ["style-loader", "css-loader"],
      },
      {
        test: /\.(png|gif|jpe?g|svg)$/i,
        type: "asset/inline",
      },
    ],
  },
  resolve: { extensions: [".js"] },
};
