pipeline {
    agent any

    environment {
        REGISTRY = "192.168.56.15:5000"
        IMAGE_FRONTEND = "${REGISTRY}/infra-frontend"
        IMAGE_BACKEND = "${REGISTRY}/infra-backend"
        TAG = "${env.BUILD_ID}"
    }

    parameters {
        string(name: 'ROLLBACK_TAG', defaultValue: '', description: 'Provide a tag to rollback to (e.g. 15). Leave empty for normal deployment.')
    }

    triggers {
        pollSCM('* * * * *')
    }

    stages {
        stage('Test & Lint') {
            when { expression { params.ROLLBACK_TAG == '' } }
            parallel {
                stage('Test Backend') {
                    when {
                        anyOf {
                            changeset "**/app/backend/**"
                            expression { currentBuild.getBuildCauses('hudson.model.Cause$UserIdCause') != null }
                        }
                    }
                    steps {
                        echo "Testing Backend (Flake8 Syntax & Bandit Security)..."
                        sh """
                        docker run --rm -v ${WORKSPACE}/app/backend:/app -w /app python:3.11-slim bash -c "pip install flake8 bandit && flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics && bandit -r ."
                        """
                    }
                }
                stage('Test VM Count') {
                    steps {
                        echo "Testing VM Configuration Match..."
                        sh """
                        docker run --rm -v ${WORKSPACE}:/workspace -w /workspace/app/backend python:3.11-slim python test_cluster.py
                        """
                    }
                }
            }
        }

        stage('Build & Push Images') {
            when { expression { params.ROLLBACK_TAG == '' } }
            parallel {
                stage('Build Frontend') {
                    when {
                        anyOf {
                            changeset "**/app/frontend/**"
                            expression { currentBuild.getBuildCauses('hudson.model.Cause$UserIdCause') != null }
                        }
                    }
                    steps {
                        echo "Building Frontend Image..."
                        sh "docker build -t ${IMAGE_FRONTEND}:${TAG} -f app/frontend/Dockerfile app/frontend"
                        sh "docker push ${IMAGE_FRONTEND}:${TAG}"
                    }
                }
                stage('Build Backend') {
                    when {
                        anyOf {
                            changeset "**/app/backend/**"
                            expression { currentBuild.getBuildCauses('hudson.model.Cause$UserIdCause') != null }
                        }
                    }
                    steps {
                        echo "Building Backend Image..."
                        sh "docker build -t ${IMAGE_BACKEND}:${TAG} -f app/backend/Dockerfile app/backend"
                        sh "docker push ${IMAGE_BACKEND}:${TAG}"
                    }
                }
            }
        }

        stage('Deploy / Rollback') {
            parallel {
                stage('Deploy Backend') {
                    when {
                        anyOf {
                            expression { params.ROLLBACK_TAG != '' }
                            changeset "**/app/backend/**"
                            expression { currentBuild.getBuildCauses('hudson.model.Cause$UserIdCause') != null }
                        }
                    }
                    steps {
                        script {
                            def deployTag = params.ROLLBACK_TAG == '' ? env.TAG : params.ROLLBACK_TAG
                            echo "Deploying Backend Tag: ${deployTag}"
                            sh """
                            ssh -o StrictHostKeyChecking=no devops@192.168.56.13 '
                                docker pull ${IMAGE_BACKEND}:${deployTag}
                                docker stop backend-app || true
                                docker rm backend-app || true
                                docker run -d --name backend-app --network host --restart always -e SERVER_IP=192.168.56.13 ${IMAGE_BACKEND}:${deployTag}
                            '
                            """
                        }
                    }
                }
                stage('Deploy Web01') {
                    when {
                        anyOf {
                            expression { params.ROLLBACK_TAG != '' }
                            changeset "**/app/frontend/**"
                            expression { currentBuild.getBuildCauses('hudson.model.Cause$UserIdCause') != null }
                        }
                    }
                    steps {
                        script {
                            def deployTag = params.ROLLBACK_TAG == '' ? env.TAG : params.ROLLBACK_TAG
                            echo "Deploying Web01 Tag: ${deployTag}"
                            sh """
                            ssh -o StrictHostKeyChecking=no devops@192.168.56.11 '
                                docker pull ${IMAGE_FRONTEND}:${deployTag}
                                docker stop frontend-app || true
                                docker rm frontend-app || true
                                docker run -d --name frontend-app -p 80:80 --restart always --hostname web01 -e SERVER_NAME=web01 ${IMAGE_FRONTEND}:${deployTag}
                            '
                            """
                        }
                    }
                }
                stage('Deploy Web02') {
                    when {
                        anyOf {
                            expression { params.ROLLBACK_TAG != '' }
                            changeset "**/app/frontend/**"
                            expression { currentBuild.getBuildCauses('hudson.model.Cause$UserIdCause') != null }
                        }
                    }
                    steps {
                        script {
                            def deployTag = params.ROLLBACK_TAG == '' ? env.TAG : params.ROLLBACK_TAG
                            echo "Deploying Web02 Tag: ${deployTag}"
                            sh """
                            ssh -o StrictHostKeyChecking=no devops@192.168.56.12 '
                                docker pull ${IMAGE_FRONTEND}:${deployTag}
                                docker stop frontend-app || true
                                docker rm frontend-app || true
                                docker run -d --name frontend-app -p 80:80 --restart always --hostname web02 -e SERVER_NAME=web02 ${IMAGE_FRONTEND}:${deployTag}
                            '
                            """
                        }
                    }
                }
                stage('Deploy Monitoring Agents') {
                    when {
                        anyOf {
                            changeset "**/ansible/roles/monitoring_logging/**"
                            expression { currentBuild.getBuildCauses('hudson.model.Cause$UserIdCause') != null }
                        }
                    }
                    steps {
                        echo "Triggering Ansible to deploy/update monitoring agents (Node Exporter, Filebeat, cAdvisor)..."
                        sh "echo 'ansible-playbook -i ansible/inventory/hosts ansible/site.yml --tags monitoring'"
                    }
                }
            }
        }
    }

    post {
        success {
            echo "Deployment of tag ${params.ROLLBACK_TAG == '' ? env.TAG : params.ROLLBACK_TAG} completed successfully!"
            sh "curl -X POST -H 'Content-type: application/json' --data '{\"text\":\"Deployment of ${params.ROLLBACK_TAG == '' ? env.TAG : params.ROLLBACK_TAG} successful!\"}' https://discord.com/api/webhooks/1518648011587190926/TUgv2ZRCu_NzqDODJ1-js6_R52kqV5WFhhsFxY7jEsqTJ7fPyAn7pTVUIOYQ7Dv34pfZ/slack || true"
        }
        failure {
            echo "Deployment of tag ${params.ROLLBACK_TAG == '' ? env.TAG : params.ROLLBACK_TAG} failed!"
            sh "curl -X POST -H 'Content-type: application/json' --data '{\"text\":\"Deployment of ${params.ROLLBACK_TAG == '' ? env.TAG : params.ROLLBACK_TAG} https://discord.com/api/webhooks/1518648011587190926/TUgv2ZRCu_NzqDODJ1-js6_R52kqV5WFhhsFxY7jEsqTJ7fPyAn7pTVUIOYQ7Dv34pfZ/slack || true"
        }
    }
}

