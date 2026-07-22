pipeline {
    agent any

    environment {
        IMAGE_FRONTEND = "frontend"
        IMAGE_BACKEND = "backend"
        TAG = "${env.BUILD_ID}"
    }

    triggers {
        pollSCM('* * * * *')
    }

    stages {
        stage('Test & Lint') {
            parallel {
                stage('Test Backend') {
                    steps {
                        echo "Testing Backend (Flake8 Syntax & Bandit Security)..."
                        sh """
                        docker run --rm -v ${WORKSPACE}/app/backend:/app -w /app python:3.11-slim bash -c "pip install flake8 bandit && flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics && bandit -r ."
                        """
                    }
                }
            }
        }

        stage('Build Images') {
            parallel {
                stage('Build Frontend') {
                    steps {
                        echo "Building Frontend Image..."
                        sh "docker build -t ${IMAGE_FRONTEND}:${TAG} -t ${IMAGE_FRONTEND}:latest -f app/frontend/Dockerfile app/frontend"
                    }
                }
                stage('Build Backend') {
                    steps {
                        echo "Building Backend Image..."
                        sh "docker build -t ${IMAGE_BACKEND}:${TAG} -t ${IMAGE_BACKEND}:latest -f app/backend/Dockerfile app/backend"
                    }
                }
            }
        }

        stage('Image Vulnerability Scanning') {
            parallel {
                stage('Scan Frontend') {
                    steps {
                        echo "Scanning Frontend Image with Trivy..."
                        // Using Trivy docker image to scan the local image socket
                        sh """
                        docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
                            aquasec/trivy:latest image --severity HIGH,CRITICAL --exit-code 1 ${IMAGE_FRONTEND}:${TAG}
                        """
                    }
                }
                stage('Scan Backend') {
                    steps {
                        echo "Scanning Backend Image with Trivy..."
                        sh """
                        docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
                            aquasec/trivy:latest image --severity HIGH,CRITICAL --exit-code 1 ${IMAGE_BACKEND}:${TAG}
                        """
                    }
                }
            }
        }

        stage('Deploy to Kubernetes') {
            steps {
                echo "Applying Kubernetes Manifests..."
                // Assuming Jenkins is running in cluster with jenkins-admin ServiceAccount
                sh """
                kubectl apply -f k8s/namespaces.yaml
                kubectl apply -f k8s/app/
                """
                
                // Trigger a rollout restart to ensure the new images are picked up
                // (Since we are using local images with :latest or a specific tag, it's good to ensure pod recreation)
                sh """
                kubectl set image deployment/backend backend=${IMAGE_BACKEND}:${TAG} -n app
                kubectl set image deployment/frontend frontend=${IMAGE_FRONTEND}:${TAG} -n app
                """
            }
        }
    }

    post {
        success {
            echo "Deployment completed successfully!"
        }
        failure {
            echo "Deployment failed!"
        }
    }
}
