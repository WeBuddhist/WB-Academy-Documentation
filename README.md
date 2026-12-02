# WeBuddhist Academy Project Documentation

Welcome to the **WeBuddhist Academy Project**. This repository contains the central documentation, technical setup instructions, and operational procedures for our customized Open edX deployment.

---

## 📚 Start Here!
If you are new to the team, please read these files in strict order. They are designed to hold your hand through the entire setup of our platform.

- 📘 [00. Getting Started: Global Prerequisites](00-getting-started-prerequisites.md)
- ⬆️ [01. Tutor Installation & Upgrade Guide](01-tutor-installation-upgrade-guide.md)
- ⚙️ [02. Tutor Setup & Customization Guide](02-tutor-setup-customization-guide.md)
- 🧩 [03. Mounting Frontend MFEs](03-mounting-frontend-mfe.md)
- 🛒 [04. Setting Up E-commerce for WeBuddhist Academy](04-WeBuddhist-Academy-ecommerce-setup.md)
- 📱 [05. Android App Development Environment Setup](05-android-app-development-environment-setup.md)
- 🔁 [16. Development, Testing & Deployment Workflow](16-development-testing-deployment-workflow.md)

## 🧩 Advanced Features & Admin
Once you're set up, refer to these documents for specific administrative tasks and deployments:

- 🤝 [06. Partner-Organization Mapping](06-partners-organization-mapping-management.md)
- 🚩 [07. Open edX Feature Flags](07-feature-flags.md)
- 🌐 [08. Transifex Setup & Management](08-transifex-setup-and-management.md)
- 🔄 [09. Tutor Server Migration Guide](09-tutor-migration-production.md)
- 🚑 [10. Troubleshooting Common Issues](10-troubleshooting.md)
- 🚀 [11. Advanced Plugins & Translations](11-advanced-plugins-and-translations.md)
- 🧩 [12. Custom ORA Component Setup](12-custom-ora-component-setup.md)
- 🗄️ [13. S3 Plugin Setup](13-s3-plugin-setup.md)
- 🎨 [14. Header, Footer & Brand Component Overrides](14-header-footer-brand-override.md)
- 🌐 [15. MFE Localization & Translation Setup](15-mfe-localization-translations.md)
- 🔀 [17. MFE Header Versioning (Post-Ulmo)](17-mfe-header-versioning.md)
- 📚 [18. Catalog MFE — Local & Server Setup](18-catalog-mfe-usage-and-page-differences.md)
- 🛠️ [19. Studio Extension MFE — Local & Staging Setup](19-studio-extension-setup.md)
- 🎙️ [20. Studio Tool Service — Local & Server Setup](20-studio-tool-service-setup.md)

---

# 📦 Core Repositories

These are our core repositories maintained under the WeBuddhist Academy project by [OpenPecha](https://github.com/OpenPecha).

### 1. [WeBuddhist Academy Theme](https://github.com/OpenPecha/Sherab-theme)
A custom theme for Open edX tailored for the WeBuddhist Academy learning platform, including branding, styles, and logos.

### 2. [edx-platform](https://github.com/OpenPecha/edx-platform.git)
Our custom fork of the Open edX core codebase.

### 3. [WeBuddhist Academy Custom Plugin](https://github.com/OpenPecha/sherab-custom-plugin)
A Django plugin extending core functionality with WeBuddhist Academy-specific backend logic and custom app APIs.

### 4. Micro-Frontends (MFEs)
- [Authentication (Authn)](https://github.com/OpenPecha/frontend-app-authn)
- [Account](https://github.com/OpenPecha/frontend-app-account)
- [Authoring (Studio)](https://github.com/OpenPecha/frontend-app-authoring)
- [Learning](https://github.com/OpenPecha/frontend-app-learning)
- [Learner Dashboard](https://github.com/OpenPecha/frontend-app-learner-dashboard)
- [Catalog](https://github.com/OpenPecha/frontend-app-catalog)
- [Studio Extension](https://github.com/Webuddhist-tech/frontend-app-studio-extension)
- [ORA (Open Response Assessment)](https://github.com/OpenPecha/frontend-app-ora)
- [Profile](https://github.com/OpenPecha/frontend-app-profile)
- [Frontend Component - Footer](https://github.com/OpenPecha/frontend-component-footer)
- [Frontend Component - Header](https://github.com/OpenPecha/frontend-component-header)

We also utilize default Open edX MFEs that do **not** have custom OpenPecha forks: Communications, Discussions, Gradebook, and ORA Grading. These still receive our custom header and footer during the Docker image build — see [17. MFE Header Versioning](17-mfe-header-versioning.md) for details.

---

# 🤝 How to Contribute

We welcome contributions from the community! Here's how you can get involved:

### 🐞 Bug Reports

If you encounter a bug or unexpected behavior:

- Open an issue in the respective repository
- Describe the problem clearly and include steps to reproduce it if possible
- This helps us track and resolve issues efficiently

### 🛠 Code Contributions

Want to contribute code? Follow these steps:

1. **Create a feature branch** off the `wbc-ulmo1-stage` branch in the respective repository
2. Make your changes and commit them.
3. **Open a Pull Request (PR)** to the `wbc-ulmo1-stage` branch.
4. One of the WeBuddhist Academy developers will review and test your contribution.
5. After approval, the changes will be merged into production.

> 🔒 **Note:** All main branches are protected and require code review before merging.

### 💬 Join the Conversation

For discussions, questions, or collaboration:

- **[Join our Discord community](https://discord.gg/8ENNuW95wx)**
- **[Visit the WeBuddhist Academy Community Forum](https://forum.openpecha.org/)**

We're excited to work together and improve the WeBuddhist Academy platform with your help!
