# AMSwarm (ICRA 2023): headless replication image, CPU only.
#
#   docker build -t amswarm:demo .
#   docker run --rm amswarm:demo
#
# The default command (docker/demo.py) runs the released configurations of AMSwarm and SCP and
# compares them with the authors' stored outputs, then the antipodal exchange of Fig. 4 with ACADO.
# The random-configuration study of Figs. 2 and 3 (hours) is docker/benchmark.py:
#
#   mkdir -m 777 out
#   docker run --rm -v "$PWD/out:/out" -e OUT_DIR=/out \
#     amswarm:demo python3 /opt/demo/benchmark.py --method am_qd --agents 10 --trials 100
#
# Melodic (GCC 7, Eigen 3.3.4) runs the unmodified sources. With GCC 9 (Noetic) computeXYZ() in
# optim_scp_swarm.cpp and deployAgent() in main_acado_nav.cpp crash: they are declared int but have
# no return statement. Adding "return 0;" at the end of both cures it.
FROM ros:melodic-ros-core-bionic

# snapshots.ros.org answers 403 Forbidden; everything needed here comes from the Ubuntu archive.
RUN rm -f /etc/apt/sources.list.d/ros1-snapshots.list \
    && apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential ca-certificates cmake curl gfortran \
        libeigen3-dev libyaml-cpp-dev python3-numpy python3-yaml \
    && rm -rf /var/lib/apt/lists/* \
    && ln -s /usr/include/eigen3/Eigen /usr/include/Eigen

# eigen-quadprog: free QP solver of the SCP baselines (the README asks for it without a version).
# The release tarball already holds its CMake submodule.
RUN mkdir /tmp/eqp \
    && curl -fsSL --retry 5 -o /tmp/eqp.tar.gz \
        https://github.com/jrl-umi3218/eigen-quadprog/releases/download/v1.1.2/eigen-quadprog-v1.1.2.tar.gz \
    && echo "521e9e8b0299891907697fcb9c76c1c53d8d0ed639e4f2e1277e70599ef26d3a  /tmp/eqp.tar.gz" | sha256sum -c - \
    && tar -xzf /tmp/eqp.tar.gz -C /tmp/eqp --strip-components=1 \
    && mkdir /tmp/eqp/build && cd /tmp/eqp/build \
    && cmake .. -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr/local -DBUILD_TESTING=OFF \
    && make -j3 && make install \
    && ldconfig && cd / && rm -rf /tmp/eqp /tmp/eqp.tar.gz

COPY amswarm /catkin_ws/src/amswarm
RUN bash -c "source /opt/ros/melodic/setup.bash && cd /catkin_ws && catkin_make -j3"

COPY docker/*.py /opt/demo/
COPY docker/reference /opt/demo/reference
RUN useradd --create-home demo
USER demo
WORKDIR /home/demo
ENV PYTHONUNBUFFERED=1 PYTHONPATH=/opt/demo
CMD ["bash", "-c", "source /catkin_ws/devel/setup.bash && python3 /opt/demo/demo.py"]
