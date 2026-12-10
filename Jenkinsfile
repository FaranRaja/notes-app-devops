pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
    }

    triggers {
        githubPush()
    }

    environment {
        NOTIFY_EMAIL = 'faranraja011@gmail.com@gmail.com'
        DB_ROOT_PASS = 'rootpass'
        DB_NAME      = 'notesdb'
        DB_USER      = 'notes_user'
        DB_PASS      = 'notes_pass'
    }

    stages {

        stage('Code Linting') {
            steps {
                checkout scm
                sh '''
                    python3 -m venv venv
                    . venv/bin/activate
                    pip install --quiet flake8
                    # Fail on syntax errors / undefined names
                    flake8 . --select=E9,F63,F7,F82 --show-source
                    # Full style report (does not fail the build)
                    flake8 . --exit-zero > flake8-report.txt
                    echo "---- Lint report ----"
                    cat flake8-report.txt
                '''
            }
            post {
                always {
                    recordIssues tools: [flake8(pattern: 'flake8-report.txt')]
                }
            }
        }

        stage('Code Build') {
            steps {
                sh '''
                    . venv/bin/activate
                    pip install -r requirements.txt
                    python -m py_compile app.py
                    pip check
                    echo "Build OK"
                '''
            }
        }

        stage('Containerized Deployment') {
            steps {
                sh '''
                    docker network inspect app-net >/dev/null 2>&1 || docker network create app-net
                    docker rm -f webapp mysql-db

                    # Database container
                    docker run -d --name mysql-db --network app-net \
                        -e MYSQL_ROOT_PASSWORD=$DB_ROOT_PASS \
                        -e MYSQL_DATABASE=$DB_NAME \
                        -e MYSQL_USER=$DB_USER \
                        -e MYSQL_PASSWORD=$DB_PASS \
                        -v mysql_data:/var/lib/mysql \
                        mysql:8.0

                    echo "Waiting for MySQL..."
                    for i in $(seq 1 40); do
                        docker exec mysql-db mysqladmin ping -h 127.0.0.1 -uroot -p$DB_ROOT_PASS --silent && break
                        sleep 3
                    done

                    # Application image + container
                    docker build -t notes-app:${BUILD_NUMBER} -t notes-app:latest .
                    docker run -d --name webapp --network app-net -p 5000:5000 \
                        -e DB_HOST=mysql-db -e DB_NAME=$DB_NAME \
                        -e DB_USER=$DB_USER -e DB_PASSWORD=$DB_PASS \
                        notes-app:latest

                    # Verify the app answers on its port
                    for i in $(seq 1 30); do
                        curl -sf http://localhost:5000/health && exit 0
                        sleep 3
                    done
                    echo "App did not become healthy"
                    docker logs webapp
                    exit 1
                '''
            }
        }

        stage('Containerized Selenium Testing') {
            steps {
                sh '''
                    docker build -t selenium-tests:latest ./selenium-tests
                    mkdir -p reports
                    docker rm -f selenium-tests
                    set +e
                    docker run --name selenium-tests --network app-net \
                        --shm-size=1g -e BASE_URL=http://webapp:5000 \
                        selenium-tests:latest
                    RC=$?
                    docker cp selenium-tests:/app/reports/report.xml reports/report.xml
                    docker rm -f selenium-tests
                    exit $RC
                '''
            }
            post {
                always {
                    junit allowEmptyResults: true, testResults: 'reports/report.xml'
                }
            }
        }
    }

    post {
        always {
            // Guarantee an attachment exists even if the pipeline died before the test stage
            sh '''
                mkdir -p reports
                if [ ! -f reports/report.xml ]; then
                    printf '%s' '<?xml version="1.0"?><testsuites><testsuite name="pipeline" tests="1" failures="1"><testcase name="pipeline_failed_before_selenium"><failure message="Pipeline failed before Selenium tests ran"/></testcase></testsuite></testsuites>' > reports/report.xml
                fi
            '''
            archiveArtifacts artifacts: 'reports/*.xml, flake8-report.txt', allowEmptyArchive: true

            emailext(
                to: "${env.NOTIFY_EMAIL}",
                subject: "Jenkins Build #${env.BUILD_NUMBER} - ${currentBuild.currentResult}",
                body: """<h3>Jenkins Pipeline Notification</h3>
                         <p><b>Build Number:</b> ${env.BUILD_NUMBER}</p>
                         <p><b>Status:</b> ${currentBuild.currentResult}</p>
                         <p><b>Build URL:</b> <a href="${env.BUILD_URL}">${env.BUILD_URL}</a></p>
                         <p>Selenium report (report.xml) is attached.</p>""",
                mimeType: 'text/html',
                attachmentsPattern: 'reports/report.xml'
            )
        }
    }
}